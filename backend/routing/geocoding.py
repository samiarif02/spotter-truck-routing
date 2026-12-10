from .http import UpstreamError, get_json

PHOTON_URL = "https://photon.komoot.io/api/"
GEOCODE_CACHE_SECONDS = 24 * 60 * 60
# Trucking rules here are in mph and lb, so results are limited to North America.
NORTH_AMERICA_BBOX = "-170,14,-50,72"


def search_places(query, limit=6):
    params = {"q": query, "limit": limit, "lang": "en", "bbox": NORTH_AMERICA_BBOX}
    data = get_json(PHOTON_URL, params, cache_seconds=GEOCODE_CACHE_SECONDS)
    if "features" not in data:
        raise UpstreamError("Place search failed")

    places = {}
    for feature in data["features"]:
        lon, lat = feature["geometry"]["coordinates"]
        label = place_label(feature["properties"])
        places.setdefault(label, {"label": label, "lat": lat, "lon": lon})
    return list(places.values())


def place_label(properties):
    parts = [
        properties.get("name"),
        properties.get("city"),
        properties.get("state"),
        properties.get("countrycode"),
    ]
    return ", ".join(dict.fromkeys(part for part in parts if part))
