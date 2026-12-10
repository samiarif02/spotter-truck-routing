from datetime import UTC, datetime

from routing.checkpoints import Checkpoint
from routing.corridor import CorridorGrid
from routing.planner import (
    CheckpointWeather,
    RoutePlan,
    compare,
    corridor_forecast,
    forecast_window,
    recommend,
    trip_warnings,
)
from routing.risk import Risk
from routing.weather import HourlyForecast

DEPARTURE = datetime(2026, 1, 5, 8, tzinfo=UTC)


def make_plan(route_id, risks, hours=5.0, miles_each=10):
    """A plan whose checkpoints each cover `miles_each` miles at the given risk levels."""
    checkpoints = [
        CheckpointWeather(
            checkpoint=Checkpoint(
                mile=i * miles_each,
                lat=0,
                lon=0,
                seconds=hours * 3600 * (i + 1) / len(risks),
                covers_miles=miles_each,
            ),
            eta=DEPARTURE,
            wind_mph=0,
            rain_in=0,
            snow_in=0,
            risk=risk,
            reason="",
        )
        for i, risk in enumerate(risks)
    ]
    plan = RoutePlan(route=None, checkpoints=checkpoints)
    plan.id = route_id
    return plan


LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = Risk


def test_risk_miles_and_average():
    plan = make_plan("A", [LOW, MODERATE, HIGH, SEVERE])
    assert plan.risk_miles[Risk.SEVERE] == 10
    assert plan.risk_miles[Risk.HIGH] == 10
    assert plan.distance_miles == 40
    assert plan.average_risk == 1.5
    assert plan.worst_risk == Risk.SEVERE


def test_fewest_severe_miles_wins_over_everything_else():
    fast_but_severe = make_plan("A", [SEVERE, LOW, LOW], hours=3)
    slow_with_high = make_plan("B", [HIGH, HIGH, HIGH], hours=9)
    assert recommend([fast_but_severe, slow_with_high]) is slow_with_high


def test_fewest_high_miles_breaks_a_severe_tie():
    a = make_plan("A", [SEVERE, HIGH, HIGH], hours=3)
    b = make_plan("B", [SEVERE, HIGH, LOW], hours=6)
    assert recommend([a, b]) is b


def test_lower_average_risk_breaks_a_high_mile_tie():
    a = make_plan("A", [HIGH, MODERATE, MODERATE], hours=3)
    b = make_plan("B", [HIGH, LOW, LOW], hours=6)
    assert recommend([a, b]) is b


def test_travel_time_breaks_a_full_risk_tie():
    a = make_plan("A", [LOW, MODERATE], hours=6)
    b = make_plan("B", [MODERATE, LOW], hours=5)
    assert recommend([a, b]) is b


def test_tiny_average_difference_does_not_beat_a_much_faster_route():
    fast = make_plan("A", [MODERATE] + [LOW] * 19, hours=5)
    long = make_plan("B", [MODERATE] + [LOW] * 24, hours=8)
    assert recommend([fast, long]) is fast


def test_no_travel_ranks_below_severe():
    no_travel = make_plan("A", [NO_TRAVEL, LOW, LOW], hours=2)
    severe = make_plan("B", [SEVERE, SEVERE, SEVERE], hours=9)
    assert recommend([no_travel, severe]) is severe


def test_compare_explains_the_deciding_criterion():
    best = make_plan("A", [HIGH, LOW], hours=4)
    assert compare(best, make_plan("B", [SEVERE, LOW])) == "0 Severe miles vs 10 on Route B"
    assert compare(best, make_plan("C", [HIGH, HIGH])) == "10 High miles vs 20 on Route C"
    assert compare(best, make_plan("D", [HIGH, LOW], hours=5.5)) == (
        "Similar weather risk to Route D (1.00 vs 1.00), 1 h 30 min faster"
    )


def test_compare_when_a_faster_route_lost_on_average_risk():
    calm = make_plan("A", [LOW] * 20, hours=9)
    best = make_plan("B", [MODERATE] + [LOW] * 19, hours=6)
    fast = make_plan("C", [MODERATE, MODERATE] + [LOW] * 18, hours=5)
    assert recommend([calm, best, fast]) is best
    assert (
        compare(best, fast) == "Lower average risk than Route C (0.05 vs 0.10), which is 1 h faster"
    )


def test_warns_when_every_route_has_no_travel_miles():
    plans = [make_plan("A", [NO_TRAVEL, LOW]), make_plan("B", [NO_TRAVEL, NO_TRAVEL])]
    warnings = trip_warnings(plans, plans[0])
    assert any("No Travel" in warning for warning in warnings)
    assert any("Only 2 distinct routes" in warning for warning in warnings)


def test_warns_about_daily_driving_limit():
    plans = [make_plan(letter, [LOW], hours=12) for letter in "ABC"]
    assert trip_warnings(plans, plans[0]) == [
        "Driving time is over the 11-hour daily limit. Arrival times assume no rest breaks."
    ]


def test_forecast_window_starts_at_midnight_and_covers_the_slider():
    departure = datetime(2026, 1, 5, 20, 30, tzinfo=UTC)
    start, hours = forecast_window(departure, trip_seconds=5 * 3600)
    assert start == datetime(2026, 1, 5, tzinfo=UTC)
    assert hours == 72


def test_forecast_window_grows_for_long_trips():
    departure = datetime(2026, 1, 5, 6, tzinfo=UTC)
    _, hours = forecast_window(departure, trip_seconds=60 * 3600)
    assert hours == 72
    _, hours = forecast_window(departure, trip_seconds=70 * 3600)
    assert hours == 96


def test_corridor_hours_start_at_the_departure_hour():
    window_start = datetime(2026, 1, 5, tzinfo=UTC)
    forecast = HourlyForecast(
        start=window_start,
        wind_mph=tuple(float(h) for h in range(72)),
        rain_in=(0.0,) * 72,
        snow_in=(0.0,) * 72,
    )
    grid = CorridorGrid(lat_step=0.2, lon_step=0.25, centers=[(40.1, -100.125)])
    departure = datetime(2026, 1, 5, 9, 40, tzinfo=UTC)

    corridor = corridor_forecast(grid, [forecast], departure, window_start, load_lb=0)

    assert corridor.start == datetime(2026, 1, 5, 9, tzinfo=UTC)
    [cell] = corridor.cells
    assert len(cell.wind_mph) == 49
    assert cell.wind_mph[0] == 9.0
    assert cell.risk[25 - 9] == Risk.MODERATE
