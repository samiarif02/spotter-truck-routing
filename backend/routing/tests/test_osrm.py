import json
import re

import pytest
import responses

from routing.osrm import NoRouteFound, find_routes, request_routes, route_summary

from .fakes import osrm_route, path

ORIGIN = (40.0, -100.0)
DESTINATION = (40.0, -98.0)
OSRM = re.compile(r"https://router\.project-osrm\.org/route/v1/driving/.*")

STRAIGHT = path(ORIGIN, DESTINATION)
NORTH = path(ORIGIN, (40.5, -99.0), DESTINATION)
SOUTH = path(ORIGIN, (39.5, -99.0), DESTINATION)


def osrm_answer(alternatives, detour):
    def callback(request):
        is_via_request = request.url.split("?")[0].count(";") == 2
        routes = [detour] if is_via_request else alternatives
        return 200, {}, json.dumps({"code": "Ok", "routes": routes})

    return callback


@responses.activate
def test_uses_osrm_alternatives_when_there_are_three():
    routes = [osrm_route(STRAIGHT), osrm_route(NORTH), osrm_route(SOUTH)]
    responses.add_callback(responses.GET, OSRM, callback=osrm_answer(routes, None))
    assert len(find_routes(ORIGIN, DESTINATION)) == 3
    assert len(responses.calls) == 1


@responses.activate
def test_adds_a_detour_when_osrm_returns_two_routes():
    alternatives = [osrm_route(STRAIGHT), osrm_route(NORTH)]
    responses.add_callback(
        responses.GET, OSRM, callback=osrm_answer(alternatives, osrm_route(SOUTH))
    )
    routes = find_routes(ORIGIN, DESTINATION)
    assert len(routes) == 3
    assert routes[2].coordinates[len(SOUTH) // 2][0] == pytest.approx(39.5)
    assert len(responses.calls) == 2


@responses.activate
def test_rejects_a_detour_that_repeats_an_existing_route():
    alternatives = [osrm_route(STRAIGHT), osrm_route(NORTH)]
    responses.add_callback(
        responses.GET, OSRM, callback=osrm_answer(alternatives, osrm_route(STRAIGHT))
    )
    assert len(find_routes(ORIGIN, DESTINATION)) == 2
    assert len(responses.calls) == 5


@responses.activate
def test_rejects_a_detour_that_is_much_slower():
    alternatives = [osrm_route(STRAIGHT), osrm_route(NORTH)]
    slow_south = osrm_route(SOUTH, seconds_per_km=200)
    responses.add_callback(responses.GET, OSRM, callback=osrm_answer(alternatives, slow_south))
    assert len(find_routes(ORIGIN, DESTINATION)) == 2


@responses.activate
def test_uses_a_slower_detour_when_nothing_faster_exists():
    alternatives = [osrm_route(STRAIGHT), osrm_route(NORTH)]
    slow_south = osrm_route(SOUTH, seconds_per_km=65)
    responses.add_callback(responses.GET, OSRM, callback=osrm_answer(alternatives, slow_south))
    routes = find_routes(ORIGIN, DESTINATION)
    assert len(routes) == 3
    assert len(responses.calls) == 5


@responses.activate
def test_drops_an_osrm_alternative_that_is_nearly_the_same_road():
    nearly_straight = path(ORIGIN, (40.004, -99.0), DESTINATION)
    alternatives = [osrm_route(STRAIGHT), osrm_route(nearly_straight)]
    responses.add_callback(
        responses.GET, OSRM, callback=osrm_answer(alternatives, osrm_route(SOUTH))
    )
    routes = find_routes(ORIGIN, DESTINATION)
    assert len(routes) == 2
    assert routes[1].coordinates[len(SOUTH) // 2][0] == pytest.approx(39.5)


@responses.activate
def test_no_route_raises():
    responses.add(responses.GET, OSRM, status=400, json={"code": "NoRoute"})
    with pytest.raises(NoRouteFound):
        find_routes(ORIGIN, (21.3, -157.8))


@responses.activate
def test_segment_times_are_scaled_to_route_duration():
    data = osrm_route(STRAIGHT)
    data["duration"] *= 1.1
    responses.add(responses.GET, OSRM, json={"code": "Ok", "routes": [data]})
    route = request_routes([ORIGIN, DESTINATION])[0]
    assert sum(route.segment_seconds) == pytest.approx(route.duration_s)


@responses.activate
def test_responses_are_cached():
    responses.add(responses.GET, OSRM, json={"code": "Ok", "routes": [osrm_route(STRAIGHT)]})
    request_routes([ORIGIN, DESTINATION])
    request_routes([ORIGIN, DESTINATION])
    assert len(responses.calls) == 1


def test_route_summary_merges_legs():
    legs = [{"summary": "I 55, I 72"}, {"summary": "I 72, US 36"}, {"summary": ""}]
    assert route_summary(legs) == "I 55, I 72, US 36"
