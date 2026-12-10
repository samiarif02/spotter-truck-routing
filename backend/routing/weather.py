from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings
from django.core.cache import cache

from .http import UpstreamError, get_json

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_CUSTOMER_URL = "https://customer-api.open-meteo.com/v1/forecast"
FORECAST_CACHE_SECONDS = 30 * 60
LOCATIONS_PER_REQUEST = 100
PARALLEL_REQUESTS = 4


@dataclass(frozen=True)
class HourlyForecast:
    start: datetime
    wind_mph: tuple
    rain_in: tuple
    snow_in: tuple

    def hour_index(self, when):
        # Open-Meteo gives one value per hour. I use the hour nearest to the
        # arrival time instead of interpolating, so the numbers shown for a
        # checkpoint are exactly what the forecast says.
        index = round((when - self.start).total_seconds() / 3600)
        return min(max(index, 0), len(self.wind_mph) - 1)

    def at(self, when):
        index = self.hour_index(when)
        return self.wind_mph[index], self.rain_in[index], self.snow_in[index]


def fetch_hourly(points, start, hours):
    """Hourly wind, rain and snow for each point, starting at `start` (UTC, on the hour)."""
    # Two decimals is about 1 km, finer than the weather models' grids, and
    # lets nearby checkpoints share one forecast.
    rounded = [(round(lat, 2), round(lon, 2)) for lat, lon in points]
    keys = {point: f"forecast:{point[0]}:{point[1]}:{start:%Y%m%d%H}:{hours}" for point in rounded}
    cached = cache.get_many(keys.values())
    by_point = {point: cached[key] for point, key in keys.items() if key in cached}

    # Open-Meteo counts every location as one call against its free limits,
    # so only the points missing from the cache are requested.
    missing = [point for point in keys if point not in by_point]
    chunks = [
        missing[i : i + LOCATIONS_PER_REQUEST]
        for i in range(0, len(missing), LOCATIONS_PER_REQUEST)
    ]
    with ThreadPoolExecutor(max_workers=PARALLEL_REQUESTS) as pool:
        results = list(pool.map(lambda chunk: _fetch_chunk(chunk, start, hours), chunks))

    for chunk, forecasts in zip(chunks, results):
        fetched = dict(zip(chunk, forecasts))
        by_point.update(fetched)
        cache.set_many(
            {keys[point]: forecast for point, forecast in fetched.items()}, FORECAST_CACHE_SECONDS
        )
    return [by_point[point] for point in rounded]


def _fetch_chunk(points, start, hours):
    params = {
        "latitude": ",".join(f"{lat:.2f}" for lat, _ in points),
        "longitude": ",".join(f"{lon:.2f}" for _, lon in points),
        "hourly": "wind_speed_10m,rain,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "start_hour": start.strftime("%Y-%m-%dT%H:%M"),
        "end_hour": (start + timedelta(hours=hours - 1)).strftime("%Y-%m-%dT%H:%M"),
    }
    url = OPEN_METEO_URL
    if settings.OPEN_METEO_API_KEY:
        url = OPEN_METEO_CUSTOMER_URL
        params["apikey"] = settings.OPEN_METEO_API_KEY
    data = get_json(url, params)
    if isinstance(data, dict):
        if data.get("error"):
            raise UpstreamError(f"Weather service error: {data.get('reason')}")
        data = [data]
    if len(data) != len(points):
        raise UpstreamError("Weather service returned the wrong number of locations")
    return [_parse(item["hourly"], start) for item in data]


def _parse(hourly, start):
    def values(name):
        return tuple(value or 0.0 for value in hourly[name])

    return HourlyForecast(
        start=start,
        wind_mph=values("wind_speed_10m"),
        rain_in=values("rain"),
        snow_in=values("snowfall"),
    )
