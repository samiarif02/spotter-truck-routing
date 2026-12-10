import math
from dataclasses import dataclass

from .geo import KM_PER_DEGREE_LAT, resample

FORECAST_HOURS = 48

# The grid is sized from the longest route so a cross-country trip doesn't turn
# into thousands of weather lookups: about 25 cells along the route and three
# across. Steps come from a short fixed list so similar trips land on the same
# cells and share cached forecasts.
CELLS_ALONG_ROUTE = 25
CELL_STEPS_DEG = (0.25, 0.3, 0.4, 0.5, 0.75, 1.0)


@dataclass(frozen=True)
class CorridorGrid:
    lat_step: float
    lon_step: float
    centers: list


def corridor_grid(routes):
    longest_km = max(route.distance_m for route in routes) / 1000
    ideal_step = longest_km / KM_PER_DEGREE_LAT / CELLS_ALONG_ROUTE
    lat_step = next((step for step in CELL_STEPS_DEG if step >= ideal_step), CELL_STEPS_DEG[-1])
    lats = [lat for route in routes for lat, _ in route.coordinates]
    middle_lat = (min(lats) + max(lats)) / 2
    lon_step = round(lat_step / math.cos(math.radians(middle_lat)), 3)

    cells = set()
    for route in routes:
        for lat, lon in resample(route.coordinates, lat_step * KM_PER_DEGREE_LAT / 2):
            row, col = math.floor(lat / lat_step), math.floor(lon / lon_step)
            cells.update((row + dr, col + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1))

    centers = [
        (round((row + 0.5) * lat_step, 4), round((col + 0.5) * lon_step, 4))
        for row, col in sorted(cells)
    ]
    return CorridorGrid(lat_step, lon_step, centers)
