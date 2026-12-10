import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .checkpoints import Checkpoint, sample_checkpoints
from .corridor import FORECAST_HOURS, corridor_grid
from .osrm import TARGET_ROUTE_COUNT, Route, find_routes
from .risk import Risk, assess, risk_level
from .weather import fetch_hourly

DAILY_DRIVING_LIMIT_HOURS = 11
AVERAGE_RISK_TOLERANCE = 0.1


@dataclass(frozen=True)
class CheckpointWeather:
    checkpoint: Checkpoint
    eta: datetime
    wind_mph: float
    rain_in: float
    snow_in: float
    risk: Risk
    reason: str


@dataclass
class RoutePlan:
    route: Route
    checkpoints: list
    id: str = ""
    risk_miles: dict = field(init=False)
    average_risk: float = field(init=False)

    def __post_init__(self):
        self.risk_miles = {level: 0.0 for level in Risk}
        weighted = 0.0
        for point in self.checkpoints:
            self.risk_miles[point.risk] += point.checkpoint.covers_miles
            weighted += point.risk * point.checkpoint.covers_miles
        self.average_risk = weighted / self.distance_miles if self.distance_miles else 0.0

    @property
    def distance_miles(self):
        return sum(point.checkpoint.covers_miles for point in self.checkpoints)

    @property
    def duration_s(self):
        return self.checkpoints[-1].checkpoint.seconds

    @property
    def worst_risk(self):
        return max(point.risk for point in self.checkpoints)

    def risk_miles_key(self):
        # No Travel isn't one of the spec's criteria, but a route that shouldn't
        # be driven at all must never beat one that is only Severe, so it is
        # compared first. Rounding keeps float noise from deciding a tie.
        return tuple(
            round(self.risk_miles[level], 1) for level in (Risk.NO_TRAVEL, Risk.SEVERE, Risk.HIGH)
        )


def recommend(plans):
    best_miles = min(plan.risk_miles_key() for plan in plans)
    contenders = [plan for plan in plans if plan.risk_miles_key() == best_miles]
    lowest_average = min(plan.average_risk for plan in contenders)
    contenders = [plan for plan in contenders if similar_average(plan.average_risk, lowest_average)]
    return min(contenders, key=lambda plan: plan.duration_s)


def similar_average(a, b):
    # Average risk is per mile, so a much longer route can lower it just by
    # spreading the same bad stretch over more road. Differences under a tenth
    # of a risk level count as a tie and travel time decides instead.
    return abs(round(a, 2) - round(b, 2)) < AVERAGE_RISK_TOLERANCE


@dataclass(frozen=True)
class CorridorCell:
    lat: float
    lon: float
    wind_mph: tuple
    rain_in: tuple
    snow_in: tuple
    risk: tuple


@dataclass(frozen=True)
class CorridorForecast:
    start: datetime
    hours: int
    lat_step: float
    lon_step: float
    cells: list


@dataclass(frozen=True)
class TripPlan:
    departure: datetime
    load_lb: int
    interval_miles: int
    routes: list
    recommended: RoutePlan
    reasons: list
    warnings: list
    corridor: CorridorForecast


def plan_trip(origin, destination, departure, load_lb, interval_miles):
    routes = find_routes(origin, destination)
    sampled = [
        sample_checkpoints(r.coordinates, r.segment_meters, r.segment_seconds, interval_miles)
        for r in routes
    ]
    grid = corridor_grid(routes)

    window_start, window_hours = forecast_window(departure, max(c[-1].seconds for c in sampled))
    checkpoint_points = [(c.lat, c.lon) for checkpoints in sampled for c in checkpoints]
    forecasts = fetch_hourly(checkpoint_points + grid.centers, window_start, window_hours)

    checkpoint_forecasts = iter(forecasts[: len(checkpoint_points)])
    plans = []
    for route, checkpoints in zip(routes, sampled):
        weather = [
            checkpoint_weather(c, next(checkpoint_forecasts), departure, load_lb)
            for c in checkpoints
        ]
        plans.append(RoutePlan(route, weather))
    plans.sort(key=lambda plan: plan.duration_s)
    for letter, plan in zip("ABC", plans):
        plan.id = letter

    recommended = recommend(plans)
    others = [plan for plan in plans if plan is not recommended]
    return TripPlan(
        departure=departure,
        load_lb=load_lb,
        interval_miles=interval_miles,
        routes=plans,
        recommended=recommended,
        reasons=[compare(recommended, other) for other in others],
        warnings=trip_warnings(plans, recommended),
        corridor=corridor_forecast(
            grid, forecasts[len(checkpoint_points) :], departure, window_start, load_lb
        ),
    )


def forecast_window(departure, trip_seconds):
    # Windows start at midnight UTC and last whole days, so every departure on
    # the same day asks for the same forecast and can reuse the cache.
    day_start = departure.replace(hour=0, minute=0, second=0, microsecond=0)
    needed = max(trip_seconds + 3600, (FORECAST_HOURS + 1) * 3600)
    days = math.ceil((departure - day_start + timedelta(seconds=needed)) / timedelta(days=1))
    return day_start, days * 24


def checkpoint_weather(checkpoint, forecast, departure, load_lb):
    eta = departure + timedelta(seconds=checkpoint.seconds)
    wind, rain, snow = forecast.at(eta)
    assessment = assess(wind, rain, snow, load_lb)
    return CheckpointWeather(checkpoint, eta, wind, rain, snow, assessment.level, assessment.reason)


def corridor_forecast(grid, forecasts, departure, window_start, load_lb):
    start = departure.replace(minute=0, second=0, microsecond=0)
    offset = int((start - window_start) / timedelta(hours=1))
    hours = slice(offset, offset + FORECAST_HOURS + 1)
    cells = []
    for (lat, lon), forecast in zip(grid.centers, forecasts):
        wind, rain, snow = (
            forecast.wind_mph[hours],
            forecast.rain_in[hours],
            forecast.snow_in[hours],
        )
        risk = tuple(int(risk_level(*values, load_lb)) for values in zip(wind, rain, snow))
        cells.append(CorridorCell(lat, lon, wind, rain, snow, risk))
    return CorridorForecast(start, FORECAST_HOURS + 1, grid.lat_step, grid.lon_step, cells)


def compare(best, other):
    name = f"Route {other.id}"
    best_miles, other_miles = best.risk_miles_key(), other.risk_miles_key()
    for level, mine, theirs in zip(
        (Risk.NO_TRAVEL, Risk.SEVERE, Risk.HIGH), best_miles, other_miles
    ):
        if mine != theirs:
            return f"{miles(mine)} {level.label} miles vs {miles(theirs)} on {name}"

    averages = f"({best.average_risk:.2f} vs {other.average_risk:.2f})"
    if not similar_average(best.average_risk, other.average_risk):
        return f"Same Severe and High miles as {name}, lower average risk {averages}"
    minutes = round((other.duration_s - best.duration_s) / 60)
    if minutes > 0:
        return f"Similar weather risk to {name} {averages}, {duration_text(minutes)} faster"
    if minutes < 0:
        # Possible when a third route has the lowest average: this one is within
        # the tolerance of it and the other one isn't, even though it is faster.
        return (
            f"Lower average risk than {name} {averages}, which is {duration_text(-minutes)} faster"
        )
    return f"Ties with {name} on weather risk and travel time"


def duration_text(minutes):
    hours, minutes = divmod(minutes, 60)
    if not hours:
        return f"{minutes} min"
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"


def miles(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def trip_warnings(plans, recommended):
    warnings = []
    if len(plans) < TARGET_ROUTE_COUNT:
        noun = "route" if len(plans) == 1 else "routes"
        warnings.append(f"Only {len(plans)} distinct {noun} found between these places.")
    if recommended.risk_miles[Risk.NO_TRAVEL] > 0:
        warnings.append(
            "Every route runs into No Travel conditions at this departure time. "
            "Consider leaving later."
        )
    if recommended.duration_s > DAILY_DRIVING_LIMIT_HOURS * 3600:
        warnings.append(
            f"Driving time is over the {DAILY_DRIVING_LIMIT_HOURS}-hour daily limit. "
            "Arrival times assume no rest breaks."
        )
    return warnings
