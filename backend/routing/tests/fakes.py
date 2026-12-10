import json
from datetime import datetime
from urllib.parse import parse_qs, urlparse

from routing.geo import haversine_km


def osrm_route(points, seconds_per_km=40, summary="I 80"):
    meters = [haversine_km(a, b) * 1000 for a, b in zip(points, points[1:])]
    seconds = [m / 1000 * seconds_per_km for m in meters]
    return {
        "distance": sum(meters),
        "duration": sum(seconds),
        "geometry": {"type": "LineString", "coordinates": [[lon, lat] for lat, lon in points]},
        "legs": [{"summary": summary, "annotation": {"distance": meters, "duration": seconds}}],
    }


def line(start, end, steps=40):
    return [
        (start[0] + (end[0] - start[0]) * i / steps, start[1] + (end[1] - start[1]) * i / steps)
        for i in range(steps + 1)
    ]


def path(*corners):
    points = []
    for start, end in zip(corners, corners[1:]):
        points.extend(line(start, end)[:-1])
    return points + [corners[-1]]


def open_meteo_callback(wind=5.0, rain=0.0, snow=0.0):
    """Answers any Open-Meteo request with constant weather for every location and hour."""

    def callback(request):
        query = parse_qs(urlparse(request.url).query)
        count = len(query["latitude"][0].split(","))
        start = datetime.fromisoformat(query["start_hour"][0])
        end = datetime.fromisoformat(query["end_hour"][0])
        hours = int((end - start).total_seconds() // 3600) + 1
        location = {
            "hourly": {
                "time": [],
                "wind_speed_10m": [wind] * hours,
                "rain": [rain] * hours,
                "snowfall": [snow] * hours,
            }
        }
        body = [location] * count if count > 1 else location
        return 200, {}, json.dumps(body)

    return callback
