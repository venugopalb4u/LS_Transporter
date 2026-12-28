"""Road distance and place names, from OpenStreetMap services. The addresses are settings,
because the free public servers are for light use only."""
import logging
import math
import threading
import time
from functools import lru_cache

import httpx

from ...core.config import settings

log = logging.getLogger("lsport.geo")
AGENT = {"User-Agent": "LSPort/1.0"}
ROAD_FACTOR = 1.3  # a road is usually longer than the straight line
_turn = threading.Lock()
_last = 0.0


def straight_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


@lru_cache(maxsize=2000)
def _road(a: tuple[float, float], b: tuple[float, float]) -> dict:
    """Only answers are cached: a failure raises, so the next request tries again."""
    url = f"{settings.routing_url}/route/v1/driving/{a[1]},{a[0]};{b[1]},{b[0]}"
    response = httpx.get(url, params={"overview": "simplified", "geometries": "geojson"}, headers=AGENT, timeout=8)
    response.raise_for_status()
    found = response.json()["routes"][0]
    return {"km": round(found["distance"] / 1000, 1), "minutes": round(found["duration"] / 60), "approximate": False,
            "line": [[lat, lng] for lng, lat in found["geometry"]["coordinates"]]}


def route(a: tuple[float, float], b: tuple[float, float]) -> dict:
    """The same two points give the same distance, so the price shown is the price booked."""
    a, b = tuple(round(x, 5) for x in a), tuple(round(x, 5) for x in b)
    if settings.routing_url:
        try:
            return _road(a, b)
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as error:
            log.warning("Road distance not available: %s", error)
    return {"km": round(straight_km(a, b) * ROAD_FACTOR, 1), "minutes": None, "approximate": True, "line": [list(a), list(b)]}


def _ask(path: str, params: dict) -> object:
    """The public place-name server allows one request a second."""
    global _last
    with _turn:
        time.sleep(max(0.0, _last + 1 - time.monotonic()))
        _last = time.monotonic()
    response = httpx.get(f"{settings.geocoder_url}/{path}", params={**params, "format": "jsonv2"}, headers=AGENT, timeout=8)
    response.raise_for_status()
    return response.json()


def _short(name: str) -> str:
    return ", ".join(name.split(", ")[:2])[:200]


@lru_cache(maxsize=500)
def _search(text: str, language: str, near: tuple[float, float] | None) -> tuple:
    params = {"q": text, "countrycodes": "in", "limit": 6, "accept-language": language}
    if near:  # prefer places around the person's village, without excluding others
        params["viewbox"] = f"{near[1] - .3},{near[0] + .3},{near[1] + .3},{near[0] - .3}"
    return tuple((_short(p["display_name"]), float(p["lat"]), float(p["lon"])) for p in _ask("search", params))


def search(text: str, language: str, near: tuple[float, float] | None) -> list[dict]:
    if not settings.geocoder_url:
        return []
    return [{"name": n, "lat": lat, "lng": lng} for n, lat, lng in _search(text, language, near)]


def name_of(lat: float, lng: float, language: str) -> str:
    if not settings.geocoder_url:
        return ""
    try:
        found = _ask("reverse", {"lat": lat, "lon": lng, "zoom": 17, "accept-language": language})
        return _short(found.get("display_name", ""))
    except (httpx.HTTPError, ValueError, AttributeError) as error:
        log.warning("Place name not available: %s", error)
        return ""
