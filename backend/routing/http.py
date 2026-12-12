import hashlib
import json
import logging

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

session = requests.Session()
session.headers["User-Agent"] = settings.ROUTING_USER_AGENT


class UpstreamError(Exception):
    pass


class RateLimited(UpstreamError):
    pass


def get_json(url, params, cache_seconds=None, timeout=20):
    key = "http:" + hashlib.sha1(json.dumps([url, params], sort_keys=True).encode()).hexdigest()
    cached = cache.get(key) if cache_seconds else None
    if cached is not None:
        return cached

    try:
        response = session.get(url, params=params, timeout=timeout)
    except requests.RequestException as exc:
        logger.warning("Request to %s failed: %s", url, type(exc).__name__)
        raise UpstreamError(f"Could not reach {_host(url)}") from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise UpstreamError(f"{_host(url)} returned an unreadable response") from exc
    if response.status_code == 429:
        logger.warning("%s rate limited us: %s", url, data)
        raise RateLimited(f"{_host(url)} is rate limiting requests. Try again in a minute.")
    if response.status_code >= 500:
        logger.warning("%s answered %s: %s", url, response.status_code, data)
        raise UpstreamError(f"{_host(url)} is unavailable right now (HTTP {response.status_code})")

    if response.ok and cache_seconds:
        cache.set(key, data, cache_seconds)
    return data


def _host(url):
    return requests.utils.urlparse(url).netloc
