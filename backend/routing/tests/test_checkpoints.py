import pytest

from routing.checkpoints import TRUCK_MAX_SPEED_MPS, sample_checkpoints, truck_segment_seconds
from routing.geo import METERS_PER_MILE


def straight_route(miles, seconds_per_mile=60):
    coordinates = [(40.0 + i * 0.01, -100.0) for i in range(miles + 1)]
    return coordinates, [METERS_PER_MILE] * miles, [seconds_per_mile] * miles


def test_checkpoints_every_interval_including_both_ends():
    checkpoints = sample_checkpoints(*straight_route(100), interval_miles=25)
    assert [c.mile for c in checkpoints] == [0, 25, 50, 75, 100]
    assert [c.seconds for c in checkpoints] == pytest.approx([0, 1500, 3000, 4500, 6000])


def test_destination_is_added_when_route_is_not_a_multiple_of_the_interval():
    checkpoints = sample_checkpoints(*straight_route(103), interval_miles=10)
    assert [c.mile for c in checkpoints][-3:] == pytest.approx([90, 100, 103])


def test_covered_miles_add_up_to_route_length():
    checkpoints = sample_checkpoints(*straight_route(103), interval_miles=25)
    assert [c.covers_miles for c in checkpoints] == pytest.approx([12.5, 25, 25, 25, 14, 1.5])
    assert sum(c.covers_miles for c in checkpoints) == pytest.approx(103)


def test_position_and_time_are_interpolated_inside_a_segment():
    coordinates = [(40.0, -100.0), (41.0, -100.0)]
    meters = [50 * METERS_PER_MILE]
    seconds = [3600]
    middle = sample_checkpoints(coordinates, meters, seconds, interval_miles=25)[1]
    assert middle.mile == 25
    assert middle.lat == pytest.approx(40.5)
    assert middle.seconds == pytest.approx(1800)


def test_route_shorter_than_interval_has_start_and_end():
    checkpoints = sample_checkpoints(*straight_route(8), interval_miles=10)
    assert [c.mile for c in checkpoints] == pytest.approx([0, 8])
    assert [c.covers_miles for c in checkpoints] == pytest.approx([4, 4])


def test_fast_segments_are_slowed_to_truck_speed():
    meters = [METERS_PER_MILE, METERS_PER_MILE]
    seconds = truck_segment_seconds(meters, [30, 90])
    assert seconds[0] == pytest.approx(METERS_PER_MILE / TRUCK_MAX_SPEED_MPS)
    assert seconds[1] == 90
