"""OFAC SDN list source client — official keyless CSV exports + TTL cache.

Official, free, no-login U.S. Treasury OFAC SDN list exports:

  * SDN main list   GET https://www.treasury.gov/ofac/downloads/sdn.csv
                    (Treasury redirects to OFAC's publication service) — 12-column
                    CSV without a header row:
                    ent_num, SDN_Name, SDN_Type, Program, Title, Call_Sign,
                    Vessel_Type, Tonnage, GRT, Vessel_Flag, Vessel_Owner, Remarks.
                    `-0-` is OFAC's "not applicable" sentinel.
  * Aliases         GET https://www.treasury.gov/ofac/downloads/alt.csv
                    ent_num, alt_num, alt_type (aka | fka | nka), alt_name, alt_remarks.
  * Extended notes  GET https://www.treasury.gov/ofac/downloads/sdn_comments.csv
                    ent_num, remarks continuation (holds extra digital currency
                    addresses that do not fit in the 1,000-char Remarks column).

The legacy plain-text ``sdnlist.txt`` download was retired and now returns
HTTP 404 (checked 2026-12-23); the CSV exports are the official machine-readable
SDN data used here. Nothing is stored; files are cached in-process for a short TTL.
"""

from __future__ import annotations

import os
import threading
import time
from datetime import datetime, timezone
from typing import Any

import httpx

USER_AGENT = os.environ.get("OFAC_USER_AGENT") or (
    "ofac-screening-api/1.0 (contact: admin@ofac-screening.example)"
)

SDN_URL = os.environ.get("OFAC_SDN_URL") or "https://www.treasury.gov/ofac/downloads/sdn.csv"
ALT_URL = os.environ.get("OFAC_ALT_URL") or "https://www.treasury.gov/ofac/downloads/alt.csv"
COMMENTS_URL = os.environ.get("OFAC_COMMENTS_URL") or "https://www.treasury.gov/ofac/downloads/sdn_comments.csv"

DEFAULT_CACHE_TTL_SECONDS = 3600.0

_MISSING = object()


class SourceError(Exception):
    """An upstream OFAC endpoint failed or returned an unusable response."""


class TTLCache:
    """Tiny thread-safe in-process cache with per-entry expiry."""

    def __init__(self) -> None:
        self._data: dict[Any, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: Any) -> Any:
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return _MISSING
            expires_at, value = item
            if expires_at <= time.monotonic():
                self._data.pop(key, None)
                return _MISSING
            return value

    def set(self, key: Any, value: Any, ttl: float) -> None:
        if ttl <= 0:
            return
        with self._lock:
            self._data[key] = (time.monotonic() + ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def cache_ttl_seconds() -> float:
    return _env_float("OFAC_CACHE_TTL_SECONDS", DEFAULT_CACHE_TTL_SECONDS)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


_CACHE = TTLCache()


def clear_cache() -> None:
    _CACHE.clear()


class SourceClient:
    """httpx-backed client for the official OFAC SDN CSV exports.

    Files are fetched once per TTL and cached in-process. Tests override the
    FastAPI dependency with an ``httpx.MockTransport`` client.
    """

    def __init__(self, http: httpx.Client, cache: TTLCache | None = None) -> None:
        self.http = http
        self.cache = cache if cache is not None else _CACHE
        self.file_requests = 0

    def fetch_file(self, url: str) -> dict[str, Any]:
        """Fetch one OFAC export file (CSV text) and cache it for the TTL."""
        ttl = cache_ttl_seconds()
        key = ("ofac_file", url)
        cached = self.cache.get(key)
        if cached is not _MISSING:
            return cached

        resp: httpx.Response | None = None
        for attempt in range(3):
            try:
                resp = self.http.get(url)
            except httpx.HTTPError as exc:
                if attempt < 2:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise SourceError(
                    f"OFAC download failed ({url}): {exc.__class__.__name__}: {exc}"
                ) from exc
            self.file_requests += 1
            if resp.status_code in (500, 502, 503, 504) and attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            break
        assert resp is not None

        if resp.status_code == 404:
            raise SourceError(f"OFAC file not found at {url} (HTTP 404).")
        if resp.status_code != 200:
            raise SourceError(
                f"OFAC download returned HTTP {resp.status_code} for {url}."
            )
        raw = resp.content or b""
        if not raw.strip():
            raise SourceError(f"OFAC download returned an empty body for {url}.")

        text = raw.decode("latin-1")
        payload = {
            "url": url,
            "status": 200,
            "bytes": len(raw),
            "text": text,
            "last_modified": resp.headers.get("last-modified"),
            "etag": resp.headers.get("etag"),
            "fetched_at": _utc_now(),
        }
        self.cache.set(key, payload, ttl)
        return payload
