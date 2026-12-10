import re
from datetime import UTC, datetime, timedelta

import pytest
import responses

from routing.http import UpstreamError
from routing.weather import fetch_hourly

from .fakes import open_meteo_callback

OPEN_METEO = re.compile(r"https://api\.open-meteo\.com/v1/forecast.*")
START = datetime(2026, 1, 5, 8, tzinfo=UTC)


@responses.activate
def test_batches_locations_and_keeps_input_order():
    responses.add_callback(responses.GET, OPEN_METEO, callback=open_meteo_callback(wind=12))
    points = [(40 + i * 0.1, -100.0) for i in range(150)]
    forecasts = fetch_hourly(points + [points[0]], START, hours=49)
    assert len(responses.calls) == 2
    assert len(forecasts) == 151
    assert len(forecasts[0].wind_mph) == 49
    assert forecasts[-1] is forecasts[0]


@responses.activate
def test_single_location_response():
    responses.add_callback(responses.GET, OPEN_METEO, callback=open_meteo_callback(rain=0.2))
    [forecast] = fetch_hourly([(40.0, -100.0)], START, hours=3)
    assert forecast.rain_in == (0.2, 0.2, 0.2)


@responses.activate
def test_requests_hours_from_the_window_start_in_gmt():
    responses.add_callback(responses.GET, OPEN_METEO, callback=open_meteo_callback())
    fetch_hourly([(40.0, -100.0)], START, hours=49)
    url = responses.calls[0].request.url
    assert "start_hour=2026-01-05T08%3A00" in url
    assert "end_hour=2026-01-07T08%3A00" in url
    assert "wind_speed_unit=mph" in url
    assert "precipitation_unit=inch" in url


@responses.activate
def test_picks_the_nearest_forecast_hour():
    responses.add_callback(responses.GET, OPEN_METEO, callback=open_meteo_callback())
    [forecast] = fetch_hourly([(40.0, -100.0)], START, hours=4)
    assert forecast.hour_index(START + timedelta(minutes=29)) == 0
    assert forecast.hour_index(START + timedelta(minutes=31)) == 1
    assert forecast.hour_index(START + timedelta(hours=10)) == 3


@responses.activate
def test_error_response_raises():
    responses.add(
        responses.GET, OPEN_METEO, status=400, json={"error": True, "reason": "Bad range"}
    )
    with pytest.raises(UpstreamError, match="Bad range"):
        fetch_hourly([(40.0, -100.0)], START, hours=4)


@responses.activate
def test_server_error_raises():
    responses.add(responses.GET, OPEN_METEO, status=503, json={})
    with pytest.raises(UpstreamError):
        fetch_hourly([(40.0, -100.0)], START, hours=4)


@responses.activate
def test_only_uncached_locations_are_requested():
    responses.add_callback(responses.GET, OPEN_METEO, callback=open_meteo_callback())
    fetch_hourly([(40.0, -100.0), (41.0, -100.0)], START, hours=4)
    fetch_hourly([(40.0, -100.0), (41.0, -100.0), (42.0, -100.0)], START, hours=4)
    assert len(responses.calls) == 2
    assert "latitude=42.00&" in responses.calls[1].request.url


@responses.activate
def test_rate_limit_has_a_clear_message():
    responses.add(responses.GET, OPEN_METEO, status=429, json={"error": True})
    with pytest.raises(UpstreamError, match="rate limiting"):
        fetch_hourly([(40.0, -100.0)], START, hours=4)


@responses.activate
def test_api_key_uses_the_customer_endpoint(settings):
    settings.OPEN_METEO_API_KEY = "test-key"
    customer = re.compile(r"https://customer-api\.open-meteo\.com/v1/forecast.*")
    responses.add_callback(responses.GET, customer, callback=open_meteo_callback())
    fetch_hourly([(40.0, -100.0)], START, hours=4)
    assert "apikey=test-key" in responses.calls[0].request.url
