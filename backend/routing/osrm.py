import math
from dataclasses import dataclass

from .geo import KM_PER_DEGREE_LAT, haversine_km, offset_point, shared_fraction
from .http import UpstreamError, get_json

OSRM_URL = "https://router.project-osrm.org/route/v1/driving/"
ROUTE_CACHE_SECONDS = 6 * 60 * 60
TARGET_ROUTE_COUNT = 3

# OSRM often returns only one or two alternatives. To still offer three options
# I route through a via point pushed sideways from the middle of the fastest
# route, and keep the result only if it is a real alternative: not much slower
# and not mostly the same roads as a route I already have.
DETOUR_OFFSETS = (0.15, -0.15, 0.3, -0.3)
MAX_DETOUR_DURATION_RATIO = 1.5
# Mountains and coastlines can leave nothing within 1.5x of the fastest time.
# Then a slower detour is still better than showing fewer than three routes.
FALLBACK_DETOUR_DURATION_RATIO = 2.0
MAX_SHARED_FRACTION = 0.85


class NoRouteFound(Exception):
    pass


@dataclass(frozen=True)
class Route:
    coordinates: list
    segment_meters: list
    segment_seconds: list
    distance_m: float
    duration_s: float
    summary: str


def find_routes(origin, destination):
    routes = []
    for route in request_routes([origin, destination], alternatives=True):
        if not routes or is_distinct(route, routes):
            routes.append(route)

    slow_detours = []
    for via in detour_points(routes[0], origin, destination):
        if len(routes) >= TARGET_ROUTE_COUNT:
            break
        try:
            candidate = request_routes([origin, via, destination])[0]
        except NoRouteFound:
            continue
        if is_distinct(candidate, routes, MAX_DETOUR_DURATION_RATIO):
            routes.append(candidate)
        else:
            slow_detours.append(candidate)

    for candidate in sorted(slow_detours, key=lambda route: route.duration_s):
        if len(routes) < TARGET_ROUTE_COUNT and is_distinct(
            candidate, routes, FALLBACK_DETOUR_DURATION_RATIO
        ):
            routes.append(candidate)
    return routes


def request_routes(points, alternatives=False):
    coordinates = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in points)
    params = {
        "alternatives": "3" if alternatives else "false",
        "overview": "full",
        "geometries": "geojson",
        "annotations": "distance,duration",
        "steps": "true",
    }
    data = get_json(OSRM_URL + coordinates, params, cache_seconds=ROUTE_CACHE_SECONDS)
    code = data.get("code")
    if code in ("NoRoute", "NoSegment"):
        raise NoRouteFound("No drivable route found between these places")
    if code != "Ok" or not data.get("routes"):
        raise UpstreamError(f"Routing service error: {data.get('message') or code}")
    return [parse_route(route) for route in data["routes"]]


def parse_route(data):
    coordinates = [(lat, lon) for lon, lat in data["geometry"]["coordinates"]]
    segment_meters = []
    segment_seconds = []
    for leg in data["legs"]:
        segment_meters.extend(leg["annotation"]["distance"])
        segment_seconds.extend(leg["annotation"]["duration"])
    if len(segment_meters) != len(coordinates) - 1:
        raise UpstreamError("Routing service returned a geometry that does not match its timings")
    # Per-segment annotations leave out turn penalties, so they add up to a bit
    # less than the route's duration. Spread the difference evenly.
    annotated = sum(segment_seconds)
    if annotated:
        segment_seconds = [seconds * data["duration"] / annotated for seconds in segment_seconds]
    return Route(
        coordinates=coordinates,
        segment_meters=segment_meters,
        segment_seconds=segment_seconds,
        distance_m=data["distance"],
        duration_s=data["duration"],
        summary=route_summary(data["legs"]),
    )


def route_summary(legs):
    names = []
    for leg in legs:
        for name in leg.get("summary", "").split(", "):
            if name and name not in names:
                names.append(name)
    return ", ".join(names[:3])


def detour_points(route, origin, destination):
    straight_km = haversine_km(origin, destination)
    north_km = (destination[0] - origin[0]) * KM_PER_DEGREE_LAT
    east_km = (destination[1] - origin[1]) * KM_PER_DEGREE_LAT * math.cos(math.radians(origin[0]))
    length = math.hypot(north_km, east_km) or 1.0
    perpendicular = (-east_km / length, north_km / length)
    middle = midpoint(route)
    return [
        offset_point(
            middle, perpendicular[0] * share * straight_km, perpendicular[1] * share * straight_km
        )
        for share in DETOUR_OFFSETS
    ]


def midpoint(route):
    half = sum(route.segment_meters) / 2
    travelled = 0.0
    for index, meters in enumerate(route.segment_meters):
        travelled += meters
        if travelled >= half:
            return route.coordinates[index + 1]
    return route.coordinates[-1]


def is_distinct(candidate, routes, max_duration_ratio=None):
    fastest = min(route.duration_s for route in routes)
    if max_duration_ratio and candidate.duration_s > fastest * max_duration_ratio:
        return False
    return all(
        shared_fraction(candidate.coordinates, route.coordinates) < MAX_SHARED_FRACTION
        for route in routes
    )
