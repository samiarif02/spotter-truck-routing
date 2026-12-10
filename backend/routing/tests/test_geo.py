import pytest

from routing.geo import haversine_km, resample, shared_fraction, simplify


def test_haversine_one_degree_of_latitude():
    assert haversine_km((40.0, -100.0), (41.0, -100.0)) == pytest.approx(111.2, abs=0.1)


def test_resample_spacing_and_ends():
    points = [(40.0, -100.0), (41.0, -100.0)]
    samples = resample(points, spacing_km=10)
    assert samples[0] == points[0]
    assert samples[-1] == points[-1]
    assert haversine_km(samples[0], samples[1]) == pytest.approx(10, rel=0.01)


def test_shared_fraction_of_identical_and_separate_paths():
    path = [(40.0, -100.0), (40.0, -99.0)]
    assert shared_fraction(path, path) == 1.0
    assert shared_fraction(path, [(41.0, -100.0), (41.0, -99.0)]) == 0.0


def test_simplify_drops_points_on_a_straight_line_but_keeps_corners():
    points = [(40.0, -100.0 + i * 0.01) for i in range(11)] + [(40.1, -99.9)]
    assert simplify(points, 0.001) == [(40.0, -100.0), (40.0, -99.9), (40.1, -99.9)]
