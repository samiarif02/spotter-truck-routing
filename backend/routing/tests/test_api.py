import re
from datetime import timedelta

import pytest
import responses
from django.utils import timezone
from rest_framework.test import APIClient

from .fakes import open_meteo_callback, osrm_route, path

OSRM = re.compile(r"https://router\.project-osrm\.org/route/v1/driving/.*")
OPEN_METEO = re.compile(r"https://api\.open-meteo\.com/v1/forecast.*")
PHOTON = re.compile(r"https://photon\.komoot\.io/api/.*")

ORIGIN = {"lat": 40.0, "lon": -100.0, "label": "Start"}
DESTINATION = {"lat": 40.0, "lon": -98.0, "label": "End"}


@pytest.fixture
def client():
    return APIClient()


def plan_body(**overrides):
    body = {
        "origin": ORIGIN,
        "destination": DESTINATION,
        "departure": (timezone.now() + timedelta(hours=2)).isoformat(),
        "load_weight_lb": 35_000,
        "interval_miles": 25,
    }
    return body | overrides


def mock_three_routes():
    routes = [
        osrm_route(path((40.0, -100.0), (40.0, -98.0)), summary="I 80"),
        osrm_route(path((40.0, -100.0), (40.4, -99.0), (40.0, -98.0)), summary="US 6"),
        osrm_route(path((40.0, -100.0), (39.6, -99.0), (40.0, -98.0)), summary="US 34"),
    ]
    responses.add(responses.GET, OSRM, json={"code": "Ok", "routes": routes})


@responses.activate
def test_plan_returns_three_ranked_routes_with_corridor(client):
    mock_three_routes()
    responses.add_callback(responses.GET, OPEN_METEO, callback=open_meteo_callback(wind=30))

    response = client.post("/api/plan/", plan_body(), format="json")

    assert response.status_code == 200
    data = response.json()
    assert [route["id"] for route in data["routes"]] == ["A", "B", "C"]
    assert data["recommended_route_id"] == "A"
    assert len(data["recommendation_reasons"]) == 2
    first = data["routes"][0]
    assert first["summary"] == "I 80"
    assert first["checkpoints"][0]["mile"] == 0
    assert first["checkpoints"][0]["risk"] == "moderate"
    assert first["risk_miles"]["moderate"] == first["distance_miles"]
    assert data["corridor"]["hours"] == 49
    assert len(data["corridor"]["cells"][0]["risk"]) == 49
    assert data["corridor"]["cells"][0]["risk"][0] == 1


@responses.activate
def test_plan_applies_load_rules(client):
    mock_three_routes()
    responses.add_callback(responses.GET, OPEN_METEO, callback=open_meteo_callback(wind=47))

    response = client.post("/api/plan/", plan_body(load_weight_lb=31_000), format="json")

    route = response.json()["routes"][0]
    assert route["worst_risk"] == "no_travel"
    assert "No Travel" in response.json()["warnings"][0]


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"interval_miles": 15}, "interval_miles"),
        ({"load_weight_lb": -1}, "load_weight_lb"),
        ({"load_weight_lb": 80_001}, "load_weight_lb"),
        ({"departure": "tomorrow"}, "departure"),
        ({"origin": {"lat": 100, "lon": 0}}, "origin"),
        ({"destination": ORIGIN}, "destination"),
    ],
)
def test_plan_rejects_bad_input(client, overrides, field):
    response = client.post("/api/plan/", plan_body(**overrides), format="json")
    assert response.status_code == 400
    assert field in response.json()


def test_plan_rejects_departure_outside_forecast_range(client):
    past = (timezone.now() - timedelta(hours=3)).isoformat()
    too_far = (timezone.now() + timedelta(days=8)).isoformat()
    for departure in (past, too_far):
        response = client.post("/api/plan/", plan_body(departure=departure), format="json")
        assert response.status_code == 400
        assert "departure" in response.json()


@responses.activate
def test_plan_reports_routing_outage(client):
    responses.add(responses.GET, OSRM, status=503, json={})
    response = client.post("/api/plan/", plan_body(), format="json")
    assert response.status_code == 502
    assert "detail" in response.json()


@responses.activate
def test_plan_reports_no_route(client):
    responses.add(responses.GET, OSRM, status=400, json={"code": "NoRoute"})
    response = client.post("/api/plan/", plan_body(), format="json")
    assert response.status_code == 422


@responses.activate
def test_geocode_returns_labelled_places(client):
    feature = {
        "geometry": {"coordinates": [-96.8, 32.78]},
        "properties": {"name": "Dallas", "state": "Texas", "countrycode": "US"},
    }
    responses.add(responses.GET, PHOTON, json={"features": [feature, feature]})
    response = client.get("/api/geocode/", {"q": "Dallas"})
    assert response.json() == [{"label": "Dallas, Texas, US", "lat": 32.78, "lon": -96.8}]


def test_geocode_ignores_short_queries(client):
    assert client.get("/api/geocode/", {"q": "Da"}).json() == []
