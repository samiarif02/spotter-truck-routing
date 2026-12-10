from bisect import bisect_left
from dataclasses import dataclass

from .geo import METERS_PER_MILE

# OSRM's public server only has a car profile, which assumes posted limits of
# 75-80 mph on many interstates. Most fleets govern trucks near 65 mph, so no
# segment is allowed to be faster than that when estimating arrival times.
TRUCK_MAX_SPEED_MPH = 65
TRUCK_MAX_SPEED_MPS = TRUCK_MAX_SPEED_MPH * METERS_PER_MILE / 3600


@dataclass(frozen=True)
class Checkpoint:
    mile: float
    lat: float
    lon: float
    seconds: float
    covers_miles: float


def truck_segment_seconds(segment_meters, segment_seconds):
    return [
        max(seconds, meters / TRUCK_MAX_SPEED_MPS)
        for meters, seconds in zip(segment_meters, segment_seconds)
    ]


def sample_checkpoints(coordinates, segment_meters, segment_seconds, interval_miles):
    """Checkpoints every `interval_miles` from the origin, plus the destination.

    Each checkpoint stands for the stretch of road that is closer to it than to
    its neighbours, so `covers_miles` adds up to the route length.
    """
    distances = [0.0]
    times = [0.0]
    for meters, seconds in zip(
        segment_meters, truck_segment_seconds(segment_meters, segment_seconds)
    ):
        distances.append(distances[-1] + meters)
        times.append(times[-1] + seconds)

    total_miles = distances[-1] / METERS_PER_MILE
    marks = [step * interval_miles for step in range(int(total_miles // interval_miles) + 1)]
    if total_miles - marks[-1] > 1e-6:
        marks.append(total_miles)

    checkpoints = []
    for index, mile in enumerate(marks):
        before = mile - marks[index - 1] if index > 0 else 0.0
        after = marks[index + 1] - mile if index + 1 < len(marks) else 0.0
        lat, lon, seconds = _locate(mile * METERS_PER_MILE, coordinates, distances, times)
        checkpoints.append(Checkpoint(mile, lat, lon, seconds, (before + after) / 2))
    return checkpoints


def _locate(target_m, coordinates, distances, times):
    index = min(max(bisect_left(distances, target_m), 1), len(distances) - 1)
    span = distances[index] - distances[index - 1]
    t = (target_m - distances[index - 1]) / span if span else 0.0
    t = min(max(t, 0.0), 1.0)
    (lat1, lon1), (lat2, lon2) = coordinates[index - 1], coordinates[index]
    return (
        lat1 + (lat2 - lat1) * t,
        lon1 + (lon2 - lon1) * t,
        times[index - 1] + (times[index] - times[index - 1]) * t,
    )
