import pytest

from routing.risk import (
    Risk,
    assess,
    rain_risk,
    risk_level,
    snow_risk,
    wind_risk,
    wind_risk_for_load,
)


@pytest.mark.parametrize(
    ("mph", "expected"),
    [
        (0, Risk.LOW),
        (24.9, Risk.LOW),
        (25, Risk.MODERATE),
        (34.9, Risk.MODERATE),
        (35, Risk.HIGH),
        (44.9, Risk.HIGH),
        (45, Risk.SEVERE),
        (54.9, Risk.SEVERE),
        (55, Risk.NO_TRAVEL),
        (90, Risk.NO_TRAVEL),
    ],
)
def test_wind_thresholds(mph, expected):
    assert wind_risk(mph) == expected


@pytest.mark.parametrize(
    ("inches", "expected"),
    [
        (0, Risk.LOW),
        (0.09, Risk.LOW),
        (0.10, Risk.MODERATE),
        (0.24, Risk.MODERATE),
        (0.25, Risk.HIGH),
        (0.49, Risk.HIGH),
        (0.50, Risk.SEVERE),
        (1.00, Risk.SEVERE),
        (1.01, Risk.NO_TRAVEL),
    ],
)
def test_rain_thresholds(inches, expected):
    assert rain_risk(inches) == expected


@pytest.mark.parametrize(
    ("inches", "expected"),
    [
        (0, Risk.LOW),
        (0.49, Risk.LOW),
        (0.5, Risk.MODERATE),
        (0.99, Risk.MODERATE),
        (1.0, Risk.HIGH),
        (1.99, Risk.HIGH),
        (2.0, Risk.SEVERE),
        (3.0, Risk.SEVERE),
        (3.01, Risk.NO_TRAVEL),
    ],
)
def test_snow_thresholds(inches, expected):
    assert snow_risk(inches) == expected


@pytest.mark.parametrize(
    ("mph", "load_lb", "expected"),
    [
        (55, 0, Risk.NO_TRAVEL),
        (60, 80_000, Risk.NO_TRAVEL),
        (45, 30_000, Risk.SEVERE),
        (45, 30_001, Risk.NO_TRAVEL),
        (54.9, 30_001, Risk.NO_TRAVEL),
        (50, 45_000, Risk.NO_TRAVEL),
        (35, 40_000, Risk.HIGH),
        (35, 40_001, Risk.SEVERE),
        (44.9, 40_001, Risk.SEVERE),
        (40, 35_000, Risk.HIGH),
        (34.9, 80_000, Risk.MODERATE),
        (10, 80_000, Risk.LOW),
    ],
)
def test_load_rules(mph, load_lb, expected):
    assert wind_risk_for_load(mph, load_lb) == expected


def test_checkpoint_takes_the_worst_condition():
    assert risk_level(wind_mph=30, rain_in=0.3, snow_in=0, load_lb=0) == Risk.HIGH
    assert risk_level(wind_mph=10, rain_in=0, snow_in=2.5, load_lb=0) == Risk.SEVERE


def test_load_rule_can_outrank_precipitation():
    assert risk_level(wind_mph=46, rain_in=0.3, snow_in=0, load_lb=35_000) == Risk.NO_TRAVEL


def test_assess_names_the_condition_that_set_the_level():
    result = assess(wind_mph=12, rain_in=0.3, snow_in=0.2, load_lb=10_000)
    assert result.level == Risk.HIGH
    assert result.reason == "Rain 0.30 in/hr"


def test_assess_mentions_load_when_it_raised_the_level():
    result = assess(wind_mph=38, rain_in=0, snow_in=0, load_lb=42_000)
    assert result.level == Risk.SEVERE
    assert result.reason == "Wind 38.0 mph with a 42,000 lb load"


def test_assess_lists_every_condition_at_the_top_level():
    result = assess(wind_mph=30, rain_in=0.15, snow_in=0, load_lb=0)
    assert result.level == Risk.MODERATE
    assert result.reason == "Wind 30.0 mph, rain 0.15 in/hr"


def test_assess_calm_weather():
    result = assess(wind_mph=5, rain_in=0, snow_in=0, load_lb=20_000)
    assert result.level == Risk.LOW
