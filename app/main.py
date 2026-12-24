"""US Sanctions & OFAC SDN Screening API — FastAPI entry point.

API.market / RapidAPI / Zyla ready: every business endpoint is a plain JSON POST
(plus GET /v1/programs) and the OpenAPI 3.1 schema is served at /openapi.json
(a static copy lives in docs/openapi.json with stable operationIds that become
MCP tool names).
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Iterator

import httpx
from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request

from . import API_NAME, __version__
from .schemas import BatchScreenRequest, ScreenRequest
from .screening import (
    BLOCK_THRESHOLD,
    DECISION_BLOCK,
    DECISION_CLEAR,
    DECISION_REVIEW,
    DEFAULT_MIN_SCORE,
    DISCLAIMER,
    ENTITY_TYPES,
    MAX_BATCH_SIZE,
    REVIEW_THRESHOLD,
    InputError,
    batch_screen_core,
    programs_core,
    screening_model,
    screen_core,
)
from .sources import ALT_URL, COMMENTS_URL, SDN_URL, USER_AGENT, SourceClient, SourceError

SOURCES = ["ofac_sdn_csv", "ofac_sdn_aliases_csv", "ofac_sdn_comments_csv"]

DESCRIPTION = """
**Screen any counterparty — person, company, vessel, aircraft, crypto wallet or call sign — against the
official U.S. Treasury OFAC Specially Designated Nationals (SDN) list in one JSON call.**

US Sanctions & OFAC SDN Screening API reads the official, free, keyless **Treasury OFAC SDN exports** —
`sdn.csv` (12-column SDN list, ~19,600 entries: individuals, entities, vessels, aircraft), `alt.csv`
(aka/fka/nka aliases, ~20,000 names) and `sdn_comments.csv` (extended remarks that hold extra digital
currency addresses) — indexes them in memory (TTL cache) and runs a deterministic **fuzzy name matcher**
that returns a ranked hit list plus an immediate `screening_decision` an AI agent or payment pipeline
can branch on.

### What you get

- **`match_score` (0–100)** per hit, with an auditable `score_breakdown`:
  `round(100 × (0.5 × token_dice + 0.5 × query_coverage))` — order-insensitive token matching that
  tolerates typos, initials, punctuation and legal-form suffixes (`LLC`, `PJSC`, `GmbH`, …).
  Exact normalized name / exact token set → **100**; query tokens are an exact subset of the listed name
  → at least **94**. Token similarity = `1 − levenshtein(a,b)/max(len(a),len(b))` (floor 0.70).
- **`screening_decision`** — `BLOCK_AND_ESCALATE` (top `match_score` ≥ 85), `MANUAL_REVIEW` (65–84),
  `CLEAR` (no hit ≥ 65 or none ≥ `min_score`), plus `decision_guidance` and `decision_rationale`.
- **`programs`** — the OFAC sanctions program codes attached to the entry (e.g. `RUSSIA-EO14024`,
  `SDGT`, `IRAN-EO13902`, `DPRK4`, `CYBER2`, `GLOMAG`, `NPWMD`), with an optional `program` filter
  (exact code or prefix such as `IRAN`).
- **`matched_name` / `matched_alias` / `alias_type`** — whether the hit came from a primary name or an
  alias (`aka` / `fka` / `nka`), plus `aliases_sample` and `alias_count`.
- **Identifier exact matches** — digital currency (crypto wallet) addresses parsed from the SDN remarks
  (`XBT`, `ETH`, `TRX`, `USDT`, …), vessel IMO numbers (7 digits) and vessel/aircraft call signs score
  **100** and return `match_type: digital_currency_address | imo_number | call_sign`.
- **`official_profile_url`** — direct link to the OFAC Sanctions List Search record
  (`https://sanctionssearch.ofac.treas.gov/Details.aspx?id=<ent_num>`), plus `remarks` (DOB, POB,
  nationality, vessel/aircraft details) and `ent_num`.
- **`list_meta`** — SDN list metadata on every response: `last_modified` (list publish header),
  `published_date`, `fetched_at`, `index_built_at`, entry/alias/program/address counts,
  cache age and TTL, and `partial` / `sources_failed` flags.
- **Batch screening** — `POST /v1/batch-screen` screens up to **50 names** per call with per-name
  matches and a summary (`block_and_escalate`, `manual_review`, `clear`).

### Endpoints

| Method | Path | operationId (MCP tool name) | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| GET | `/` | `service_index` | Service metadata + scoring/decision model + endpoint list |
| POST | `/v1/screen` | `ofac_screen` | Screen one name / crypto address / IMO number / call sign |
| POST | `/v1/batch-screen` | `ofac_batch_screen` | Screen up to 50 names in one call |
| GET | `/v1/programs` | `ofac_programs` | OFAC sanctions programs with entry counts + list metadata |

### Screening model (v1.0, auditable)

```
match_score = round(100 × (0.5 × token_dice + 0.5 × query_coverage))
  token_similarity(a,b) = 1 − levenshtein(a,b) / max(len(a), len(b))   (below 0.70 → 0; initials → 0.60)
  token_dice     = (Σ best token similarity for query tokens + Σ for listed tokens) / (|q| + |c|)
  query_coverage = Σ best token similarity for query tokens / |q|
  exact normalized name or exact token set → 100
  all query tokens exact-match a subset of listed tokens → at least 94

screening_decision = BLOCK_AND_ESCALATE  top match_score ≥ 85
                     MANUAL_REVIEW       top match_score 65–84
                     CLEAR               no match ≥ 65 (or none ≥ min_score; default min_score = 60)
```

Legal-form suffixes (`LLC`, `INC`, `LTD`, `CORP`, `PLC`, `SA`, `AG`, `GMBH`, `PJSC`, `OOO`, `PAO`, …) and
`THE` are stripped before token matching, so `Sberbank of Russia PJSC` matches `SBERBANK OF RUSSIA`.
Order is ignored, so `Abu Abbas` matches `ABBAS, Abu`.

### Sources and compliance

- Official public U.S. Treasury OFAC SDN CSV exports (`sdn.csv`, `alt.csv`, `sdn_comments.csv`) — no API
  key, no login. The files are fetched once and cached in-process for `OFAC_CACHE_TTL_SECONDS`
  (default 3600 s); every response reports `list_meta.fetched_at` / `last_modified`.
- Stateless: nothing about your queries is stored.
- **Honest limits:** screening covers the **OFAC SDN list only** (not OFAC non-SDN/consolidated lists,
  BIS Entity List, UK OFSI, EU consolidated list, or UN list). Fuzzy matching is lexical — it does not
  use dates of birth, nationalities, addresses or document numbers supplied by the caller, so a hit is a
  candidate match that must be verified against the official OFAC record (linked in every hit) before
  any block, freeze or rejection decision. The SDN list is updated by Treasury on its own schedule;
  `list_meta.last_modified` / `published_date` tell you which publication the screening used.
- Informational compliance aid only — not legal advice and not a determination of sanctions liability.
  Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury.
"""


# OpenAPI media-type level examples (picked up by API.market / gateway test tools)
ROOT_RESPONSE_EXAMPLE = json.loads(r"""
{
  "service": "ofac-screening-api",
  "name": "US Sanctions & OFAC SDN Screening API",
  "version": "1.0.0",
  "endpoints": ["GET /health", "POST /v1/screen", "POST /v1/batch-screen", "GET /v1/programs"],
  "sources": ["ofac_sdn_csv", "ofac_sdn_aliases_csv", "ofac_sdn_comments_csv"]
}
""")
HEALTH_RESPONSE_EXAMPLE = json.loads(r"""
{
  "status": "ok",
  "service": "ofac-screening-api",
  "version": "1.0.0",
  "sources": ["ofac_sdn_csv", "ofac_sdn_aliases_csv", "ofac_sdn_comments_csv"]
}
""")
SCREEN_REQUEST_EXAMPLE = json.loads(r"""
{"name": "Vladimir Putin", "entity_type": "individual", "limit": 5}
""")
SCREEN_RESPONSE_EXAMPLE = json.loads(r"""
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "724baefdf784",
  "generated_at": "2026-12-23T00:47:30Z",
  "screening_decision": "BLOCK_AND_ESCALATE",
  "top_match_score": 100,
  "match_count": 1,
  "matches": [
    {
      "ent_num": "35096",
      "sdn_name": "PUTIN, Vladimir Vladimirovich",
      "sdn_type": "individual",
      "programs": ["RUSSIA-EO14024"],
      "match_score": 100,
      "match_type": "exact_token_set",
      "matched_name": "PUTIN, Vladimir",
      "matched_alias": true,
      "alias_type": "aka",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
    }
  ],
  "list_meta": {
    "entry_count": 19600,
    "alias_count": 20000,
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "partial": false
  }
}
""")
BATCH_REQUEST_EXAMPLE = json.loads(r"""
{"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"], "limit": 3}
""")
BATCH_RESPONSE_EXAMPLE = json.loads(r"""
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "batch_screen",
  "summary": {
    "total_screened": 3,
    "block_and_escalate": 2,
    "manual_review": 0,
    "clear": 1,
    "max_match_score": 100
  },
  "results": [
    {"name": "Vladimir Putin", "screening_decision": "BLOCK_AND_ESCALATE", "top_match_score": 100, "match_count": 1},
    {"name": "Gazprombank", "screening_decision": "BLOCK_AND_ESCALATE", "top_match_score": 100, "match_count": 1},
    {"name": "Acme Trading LLC", "screening_decision": "CLEAR", "top_match_score": 0, "match_count": 0}
  ]
}
""")
PROGRAMS_RESPONSE_EXAMPLE = json.loads(r"""
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "programs",
  "program_count": 2,
  "total_entries": 3,
  "programs": [
    {"program": "RUSSIA-EO14024", "family": "RUSSIA", "entry_count": 2, "label": "Russia-related sanctions"},
    {"program": "IRAN-EO13902", "family": "IRAN", "entry_count": 1, "label": "Iran-related sanctions"}
  ],
  "list_meta": {"entry_count": 19600, "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT"}
}
""")

app = FastAPI(
    title="US Sanctions & OFAC SDN Screening API",
    version=__version__,
    description=DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={"name": "US Sanctions & OFAC SDN Screening API"},
    license_info={"name": "Commercial API - RapidAPI / API.market listing"},
    servers=[{"url": "/", "description": "Current host (RapidAPI / API.market gateway or direct deployment)"}],
    openapi_tags=[
        {"name": "health", "description": "Liveness and service info"},
        {"name": "screening", "description": "Single and batch OFAC SDN screening (fuzzy name, crypto address, IMO, call sign)"},
        {"name": "programs", "description": "OFAC sanctions programs and SDN list metadata"},
    ],
)


def verify_proxy_secret(request: Request) -> None:
    """Optional gateway secret check (not exposed as an OpenAPI parameter).

    When ``RAPIDAPI_PROXY_SECRET`` is set in the environment, requests must carry the matching
    ``X-RapidAPI-Proxy-Secret`` header (the gateway sends it automatically for secret-protected APIs).
    When the variable is unset the check is disabled. The header is read from the raw request so it
    does not appear as an input parameter in the public OpenAPI schema.
    """
    expected = os.environ.get("RAPIDAPI_PROXY_SECRET")
    if not expected:
        return
    supplied = request.headers.get("X-RapidAPI-Proxy-Secret")
    if not supplied or supplied != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-RapidAPI-Proxy-Secret header.")


def get_source_client() -> Iterator[SourceClient]:
    """FastAPI dependency: an httpx-backed OFAC CSV client scoped to one request.

    Tests override this dependency with an ``httpx.MockTransport`` client.
    """
    timeout = httpx.Timeout(45.0, connect=10.0)
    with httpx.Client(
        timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Accept": "text/csv, text/plain, */*"},
        follow_redirects=True,
    ) as http:
        yield SourceClient(http)


def _envelope(endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "api_version": __version__,
        "service": API_NAME,
        "endpoint": endpoint,
        "request_id": uuid.uuid4().hex[:12],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        **payload,
    }


def _handle_errors(fn, *args, **kwargs) -> dict[str, Any]:
    try:
        return fn(*args, **kwargs)
    except InputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SourceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get(
    "/",
    tags=["health"],
    summary="Service index",
    operation_id="service_index",
    description="Service metadata, version, endpoint list, screening/decision model and data sources.",
    responses={
        200: {
            "description": "Service index",
            "content": {"application/json": {"example": ROOT_RESPONSE_EXAMPLE}},
        }
    },
)
def root() -> dict[str, Any]:
    return {
        "service": API_NAME,
        "name": "US Sanctions & OFAC SDN Screening API",
        "version": __version__,
        "description": (
            "Fuzzy screen counterparties (individuals, companies, vessels, aircraft, crypto wallet "
            "addresses, IMO numbers, call signs) against the official U.S. Treasury OFAC SDN list. "
            "Returns match_score (0–100), screening_decision (BLOCK_AND_ESCALATE / MANUAL_REVIEW / "
            "CLEAR), OFAC program codes, matched alias, official OFAC profile link and list metadata."
        ),
        "docs": "/docs",
        "openapi": "/openapi.json",
        "endpoints": [
            "GET /health",
            "POST /v1/screen",
            "POST /v1/batch-screen",
            "GET /v1/programs",
        ],
        "sources": SOURCES,
        "source_urls": {"sdn": SDN_URL, "aliases": ALT_URL, "comments": COMMENTS_URL},
        "screening_model": screening_model(),
        "decision_guidance": {
            DECISION_BLOCK: f"top match_score >= {BLOCK_THRESHOLD}",
            DECISION_REVIEW: f"top match_score {REVIEW_THRESHOLD}-{BLOCK_THRESHOLD - 1}",
            DECISION_CLEAR: f"no match with match_score >= {REVIEW_THRESHOLD} (or none >= min_score)",
        },
        "defaults": {
            "min_score": DEFAULT_MIN_SCORE,
            "limit": 5,
            "batch_limit_per_name": 3,
            "max_batch_size": MAX_BATCH_SIZE,
            "entity_types": ENTITY_TYPES,
        },
        "disclaimer": DISCLAIMER,
    }


@app.get(
    "/health",
    tags=["health"],
    summary="Health check",
    operation_id="health_check",
    description="Liveness probe. Returns status, service name, version and the OFAC source list.",
    responses={
        200: {
            "description": "Liveness probe",
            "content": {"application/json": {"example": HEALTH_RESPONSE_EXAMPLE}},
        }
    },
)
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": API_NAME,
        "version": __version__,
        "sources": SOURCES,
    }


@app.post(
    "/v1/screen",
    tags=["screening"],
    summary="Screen one name against the OFAC SDN list",
    operation_id="ofac_screen",
    description=(
        "Fuzzy-screen a `name` (person, company, vessel, aircraft, alias, digital currency address, "
        "7-digit vessel IMO number or call sign) against the official OFAC SDN list (primary names + "
        "aka/fka/nka aliases). Returns `screening_decision` (`BLOCK_AND_ESCALATE` ≥ 85, "
        "`MANUAL_REVIEW` 65–84, `CLEAR` < 65), `decision_guidance`, `decision_rationale`, "
        "`top_match_score`, ranked `matches` (each with `match_score` 0–100 + `score_breakdown`, "
        "`match_type`, `matched_name`, `matched_alias`, `alias_type`, `programs`, `sdn_type`, "
        "`title`, `remarks`, `digital_currency_addresses`, `imo_number`, `call_sign`, "
        "`official_profile_url`), `list_meta` (SDN list `last_modified`, `published_date`, "
        "`fetched_at`, counts, cache TTL) and `evidence`. Optional filters: `entity_type` "
        "(`individual` / `entity` / `vessel` / `aircraft`), `program` (exact code or prefix such as "
        "`RUSSIA-EO14024`, `SDGT`, `IRAN`), `min_score` (default 60), `limit` (default 5, max 25) "
        "and `include_aliases` (default true)."
    ),
    dependencies=[Depends(verify_proxy_secret)],
    response_description="Screening decision, ranked OFAC SDN matches, list metadata and evidence.",
    openapi_extra={
        "requestBody": {"content": {"application/json": {"example": SCREEN_REQUEST_EXAMPLE}}}
    },
    responses={
        200: {
            "description": "Screening decision, ranked OFAC SDN matches, list metadata and evidence.",
            "content": {"application/json": {"example": SCREEN_RESPONSE_EXAMPLE}},
        }
    },
)
def screen(
    request: ScreenRequest = Body(...),
    sc: SourceClient = Depends(get_source_client),
) -> dict[str, Any]:
    payload = _handle_errors(
        screen_core,
        sc,
        name=request.name,
        entity_type=request.entity_type,
        program=request.program,
        min_score=request.min_score,
        limit=request.limit,
        include_aliases=request.include_aliases,
    )
    return _envelope("screen", payload)


@app.post(
    "/v1/batch-screen",
    tags=["screening"],
    summary="Screen up to 50 names against the OFAC SDN list in one call",
    operation_id="ofac_batch_screen",
    description=(
        "Screen a list of 1–50 `names` (each a person, company, vessel, aircraft, crypto wallet "
        "address, IMO number or call sign) in one call. Returns `results` in input order — each with "
        "`name`, `screening_decision`, `decision_guidance`, `top_match_score`, `match_count` and "
        "ranked `matches` (same shape as POST /v1/screen) — plus `summary` "
        "(`total_screened`, `block_and_escalate`, `manual_review`, `clear`, `with_matches`, "
        "`max_match_score`). Shared filters: `entity_type`, `program` (exact code or prefix), "
        "`min_score` (default 60), `limit` (per name, default 3, max 25), `include_aliases`."
    ),
    dependencies=[Depends(verify_proxy_secret)],
    response_description="Per-name screening results in input order, batch summary, list metadata and evidence.",
    openapi_extra={
        "requestBody": {"content": {"application/json": {"example": BATCH_REQUEST_EXAMPLE}}}
    },
    responses={
        200: {
            "description": "Per-name screening results in input order, batch summary, list metadata and evidence.",
            "content": {"application/json": {"example": BATCH_RESPONSE_EXAMPLE}},
        }
    },
)
def batch_screen(
    request: BatchScreenRequest = Body(...),
    sc: SourceClient = Depends(get_source_client),
) -> dict[str, Any]:
    payload = _handle_errors(
        batch_screen_core,
        sc,
        names=request.names,
        entity_type=request.entity_type,
        program=request.program,
        min_score=request.min_score,
        limit=request.limit,
        include_aliases=request.include_aliases,
    )
    return _envelope("batch_screen", payload)


@app.get(
    "/v1/programs",
    tags=["programs"],
    summary="OFAC sanctions programs with entry counts and SDN list metadata",
    operation_id="ofac_programs",
    description=(
        "List every OFAC sanctions program code present in the loaded SDN list with its `entry_count`, "
        "`family` (code prefix, e.g. `IRAN` for IRAN-EO13902) and a plain-language `label` where known. "
        "Use these codes as the `program` filter on /v1/screen and /v1/batch-screen. Also returns "
        "`list_meta`: SDN list `last_modified`, `published_date`, `fetched_at`, `index_built_at`, "
        "entry/alias/program/digital-currency-address counts and cache TTL. Optional `q` filters "
        "programs by case-insensitive substring on code or label."
    ),
    dependencies=[Depends(verify_proxy_secret)],
    response_description="OFAC program catalog with entry counts and SDN list metadata.",
    responses={
        200: {
            "description": "OFAC program catalog with entry counts and SDN list metadata.",
            "content": {"application/json": {"example": PROGRAMS_RESPONSE_EXAMPLE}},
        }
    },
)
def programs(
    q: str | None = Query(
        None,
        max_length=80,
        description="Optional case-insensitive substring filter on program code or label (e.g. `IRAN`).",
    ),
    sc: SourceClient = Depends(get_source_client),
) -> dict[str, Any]:
    payload = _handle_errors(programs_core, sc, q=q)
    return _envelope("programs", payload)
