import math

EARTH_RADIUS_KM = 6371.0088
METERS_PER_MILE = 1609.344
KM_PER_DEGREE_LAT = 111.32


def haversine_km(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def offset_point(point, north_km, east_km):
    lat, lon = point
    return (
        lat + north_km / KM_PER_DEGREE_LAT,
        lon + east_km / (KM_PER_DEGREE_LAT * math.cos(math.radians(lat))),
    )


def resample(points, spacing_km):
    """Return points spaced roughly spacing_km apart along the polyline."""
    if not points:
        return []
    result = [points[0]]
    next_at = spacing_km
    for start, end in zip(points, points[1:]):
        length = haversine_km(start, end)
        while next_at <= length:
            t = next_at / length
            result.append((start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t))
            next_at += spacing_km
        next_at -= length
    if result[-1] != points[-1]:
        result.append(points[-1])
    return result


def shared_fraction(path, other, spacing_km=1.0, cell_deg=0.01):
    """Share of `path` that runs within about one grid cell of `other`."""
    other_cells = {
        (round(lat / cell_deg), round(lon / cell_deg)) for lat, lon in resample(other, spacing_km)
    }
    samples = resample(path, spacing_km)
    shared = 0
    for lat, lon in samples:
        row, col = round(lat / cell_deg), round(lon / cell_deg)
        if any((row + dr, col + dc) in other_cells for dr in (-1, 0, 1) for dc in (-1, 0, 1)):
            shared += 1
    return shared / len(samples)


def simplify(points, tolerance_deg):
    """Douglas-Peucker in plain degrees. Only used to thin out drawn lines."""
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        farthest, distance = None, tolerance_deg
        for index in range(first + 1, last):
            offset = _distance_to_segment(points[index], points[first], points[last])
            if offset > distance:
                farthest, distance = index, offset
        if farthest is not None:
            keep[farthest] = True
            stack.extend([(first, farthest), (farthest, last)])
    return [point for point, kept in zip(points, keep) if kept]


def _distance_to_segment(point, start, end):
    dy, dx = end[0] - start[0], end[1] - start[1]
    length_squared = dx * dx + dy * dy
    if length_squared == 0:
        return math.hypot(point[0] - start[0], point[1] - start[1])
    t = ((point[0] - start[0]) * dy + (point[1] - start[1]) * dx) / length_squared
    t = min(max(t, 0.0), 1.0)
    return math.hypot(point[0] - (start[0] + t * dy), point[1] - (start[1] + t * dx))
