"""A small in-memory limit per address for the sign-in and register calls (one API process)."""
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from .config import settings

_hits: dict[str, deque] = defaultdict(deque)


def reset() -> None:
    _hits.clear()


def client_ip(request: Request) -> str:
    if settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "?"


def limit(name: str, count: int, seconds: int):
    def check(request: Request) -> None:
        now = time.monotonic()
        hits = _hits[f"{name}:{client_ip(request)}"]
        while hits and hits[0] < now - seconds:
            hits.popleft()
        if len(hits) >= count:
            raise HTTPException(429, "Too many tries. Please wait a few minutes")
        hits.append(now)

    return check
