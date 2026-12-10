from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def key(self):
        return self.name.lower()

    @property
    def label(self):
        return self.name.replace("_", " ").title()


# The table gives wind as whole mph bands ("45-54"), so each band runs up to,
# but not including, the next threshold.
NO_TRAVEL_WIND_MPH = 55
SEVERE_WIND_MPH = 45
HIGH_WIND_MPH = 35
MODERATE_WIND_MPH = 25
HEAVY_LOAD_SEVERE_WIND_LB = 30_000
HEAVY_LOAD_HIGH_WIND_LB = 40_000


@dataclass(frozen=True)
class Assessment:
    level: Risk
    reason: str


def wind_risk(mph):
    if mph >= NO_TRAVEL_WIND_MPH:
        return Risk.NO_TRAVEL
    if mph >= SEVERE_WIND_MPH:
        return Risk.SEVERE
    if mph >= HIGH_WIND_MPH:
        return Risk.HIGH
    if mph >= MODERATE_WIND_MPH:
        return Risk.MODERATE
    return Risk.LOW


def rain_risk(inches_per_hour):
    # The table's ranges share their edges (0.10-0.25, 0.25-0.50). I read each
    # edge as the start of the higher band, except 1.00 which the table puts in
    # Severe because No Travel is "> 1.00".
    if inches_per_hour > 1.0:
        return Risk.NO_TRAVEL
    if inches_per_hour >= 0.5:
        return Risk.SEVERE
    if inches_per_hour >= 0.25:
        return Risk.HIGH
    if inches_per_hour >= 0.1:
        return Risk.MODERATE
    return Risk.LOW


def snow_risk(inches_per_hour):
    if inches_per_hour > 3.0:
        return Risk.NO_TRAVEL
    if inches_per_hour >= 2.0:
        return Risk.SEVERE
    if inches_per_hour >= 1.0:
        return Risk.HIGH
    if inches_per_hour >= 0.5:
        return Risk.MODERATE
    return Risk.LOW


def wind_risk_for_load(mph, load_lb):
    level = wind_risk(mph)
    if level == Risk.SEVERE and load_lb > HEAVY_LOAD_SEVERE_WIND_LB:
        return Risk.NO_TRAVEL
    if level == Risk.HIGH and load_lb > HEAVY_LOAD_HIGH_WIND_LB:
        return Risk.SEVERE
    return level


def risk_level(wind_mph, rain_in, snow_in, load_lb):
    return max(wind_risk_for_load(wind_mph, load_lb), rain_risk(rain_in), snow_risk(snow_in))


def assess(wind_mph, rain_in, snow_in, load_lb):
    wind_level = wind_risk_for_load(wind_mph, load_lb)
    wind_text = f"wind {wind_mph:.1f} mph"
    if wind_level != wind_risk(wind_mph):
        wind_text += f" with a {load_lb:,} lb load"

    factors = [
        (wind_level, wind_text),
        (rain_risk(rain_in), f"rain {rain_in:.2f} in/hr"),
        (snow_risk(snow_in), f"snow {snow_in:.2f} in/hr"),
    ]
    level = max(factor_level for factor_level, _ in factors)
    if level == Risk.LOW:
        return Assessment(level, "All conditions below Moderate thresholds")
    reason = ", ".join(text for factor_level, text in factors if factor_level == level)
    return Assessment(level, reason[0].upper() + reason[1:])
