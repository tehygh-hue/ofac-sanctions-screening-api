# US Sanctions & OFAC SDN Screening API

FastAPI service that fuzzy-screens any counterparty — **individual, company, vessel, aircraft, alias, crypto wallet address, vessel IMO number or call sign** — against the official **U.S. Treasury OFAC Specially Designated Nationals (SDN) list** (no API key) and returns a ranked hit list with a **`match_score` (0–100)** and an immediate **`screening_decision`** (`BLOCK_AND_ESCALATE` / `MANUAL_REVIEW` / `CLEAR`).

Part of the Track 3 high-value B2B API line (`monetization_2500/rapidapi-08-ofac-screening`). Built to be listed on **API.market / RapidAPI / Zyla** with an auto-generated **MCP endpoint** (stable `operationId`s in OpenAPI 3.1).

## Live deployment & status (2026-12-25)

| Item | Value |
| --- | --- |
| Base URL | https://ofac-sanctions-screening-api.onrender.com |
| Health check | https://ofac-sanctions-screening-api.onrender.com/health — HTTP 200 `{"status":"ok", ...}` (verified 2026-12-25) |
| Docs / OpenAPI | https://ofac-sanctions-screening-api.onrender.com/docs · https://ofac-sanctions-screening-api.onrender.com/openapi.json (repo `docs/openapi.json` is canonical — updated 2026-12-25; reflected in live `/openapi.json` after the next Render deploy) |
| API.market listing | https://api.market/store/workflowrefugee/ofac-sanctions-screening — **In Review** (re-submitted 2026-12-24; store preview returns 404 until approved) |
| MCP endpoint | https://prod.api.market/api/mcp/workflowrefugee/ofac-sanctions-screening — activates after API.market approval |
| Catalog / hub | https://tehygh-hue.github.io/b2b-api-mcp-hub/#ofac-sanctions-screening |

### Quick start (live)

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -d '{"name": "Vladimir Putin"}'
```

Direct calls to the Render URL above need no auth header (verified 2026-12-25). Through the API.market gateway, add the auth header shown in the API.market dashboard.

### Pricing (API.market, 2026-12-24)

| Plan | Price | Quota | Limit | Notes |
| --- | --- | --- | --- | --- |
| **Free trial** | $0 | 50 calls / 7 days | HARD — no overage calls | Evaluation, all 5 endpoints |
| **Pro** | $19 / mo | 1,000 calls / mo | HARD | KYC / onboarding pipelines, small watchlists (batch counts as 1 request) |
| **Ultra** | $49 / mo | 5,000 calls / mo | HARD | Payment / trade-finance screening, agent pipelines, bulk counterparty lists |

The RapidAPI draft (`RAPIDAPI_LISTING.md`) keeps a separate ladder: Free 20/mo · Pro $19/mo 1,000 · Ultra $49/mo 5,000 (not submitted yet).

## Endpoints

| Method | Path | operationId (MCP tool name) | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| GET | `/` | `service_index` | Service metadata, endpoint list, screening/decision model |
| POST | `/v1/screen` | `ofac_screen` | Screen one name / crypto address / IMO number / call sign |
| POST | `/v1/batch-screen` | `ofac_batch_screen` | Screen up to 50 names in one call |
| GET | `/v1/programs` | `ofac_programs` | OFAC sanctions programs with entry counts + SDN list metadata |
| GET | `/openapi.json` | — | OpenAPI 3.1 schema (static copy: `docs/openapi.json`) |
| GET | `/docs` | — | Swagger UI |

Every response uses one envelope: `api_version`, `service`, `endpoint`, `request_id`, `generated_at`, then the payload.

## Data sources (official Treasury OFAC exports, keyless)

| Source | File | Use |
| --- | --- | --- |
| SDN main list | `https://www.treasury.gov/ofac/downloads/sdn.csv` (→ OFAC publication service) | 12-column CSV, ~19,600 entries: `ent_num`, `SDN_Name`, `SDN_Type` (`individual` / `entity` / `vessel` / `aircraft`), `Program` (e.g. `SDGT] [IFSR`), `Title`, `Call_Sign`, vessel fields, `Remarks` |
| SDN aliases | `https://www.treasury.gov/ofac/downloads/alt.csv` | ~20,000 aka / fka / nka alias names per `ent_num` |
| Extended notes | `https://www.treasury.gov/ofac/downloads/sdn_comments.csv` | `Remarks` continuation for long records — holds ~540 extra digital currency addresses that do not fit in the 1,000-char `Remarks` column |

Parsed identifiers from `Remarks` (base + extended):

- **Digital currency (crypto wallet) addresses** — `Digital Currency Address - <CUR> <ADDRESS>` (`XBT`, `ETH`, `TRX`, `USDT`, `LTC`, `XMR`, `SOL`, …; ~1,079 addresses on the 2026-12-18 list), indexed for exact lookup.
- **Vessel IMO numbers** — `IMO <7 digits>` (e.g. `IMO 7406784` → `EBANO`).
- **Vessel / aircraft call signs** — `Call_Sign` column (e.g. `CL2192` → `MAR AZUL`).

> The legacy plain-text `sdnlist.txt` endpoint now returns HTTP 404 (retired by Treasury; checked 2026-12-23). The CSV exports above are the official machine-readable SDN data used here. Every request sends a declarative **`User-Agent`** (`OFAC_USER_AGENT`); files are fetched sequentially once per TTL and cached in-process (default 3600 s) — the index is rebuilt automatically after the TTL. Nothing about queries is stored.

### List metadata (`list_meta`)

Returned on every screening / programs response:

- `last_modified` — HTTP `Last-Modified` of the live sdn.csv publication (e.g. `Fri, 18 Dec 2026 16:32:31 GMT`), `published_date` (`YYYY-MM-DD`)
- `fetched_at`, `index_built_at`
- `entry_count`, `alias_count`, `program_count`, `digital_currency_address_count`, `type_counts`
- `files[]` (name, url, bytes, last_modified, fetched_at), `partial`, `sources_failed`
- `cache_age_seconds`, `cache_ttl_seconds`, `cache_expires_in_seconds`

Live snapshot at build time: **19,635** SDN entries (7,603 individual · 10,133 entity · 1,556 vessel · 343 aircraft) · **20,245** aliases · **72** programs · **1,079** digital currency addresses · list Last-Modified `2026-12-18`.

## Screening model (v1.0, auditable)

```
match_score = round(100 × (0.5 × token_dice + 0.5 × query_coverage))

  token_similarity(a,b) = 1 − levenshtein(a,b) / max(len(a), len(b))
                          tokens below 0.70 → 0; single-letter initials → 0.60
  token_dice     = (Σ best token similarity for query tokens + Σ for listed tokens)
                   / (query token count + listed token count)
  query_coverage = Σ best token similarity for query tokens / query token count
  exact normalized name or exact token set → 100
  all query tokens exact-match a subset of the listed name's tokens → at least 94

screening_decision = BLOCK_AND_ESCALATE   top match_score ≥ 85
                     MANUAL_REVIEW        top match_score 65–84
                     CLEAR                no match with match_score ≥ 65 (or none ≥ min_score; default 60)

Exact identifier hits — digital currency address, vessel IMO number, call sign — score 100.
```

- **Order-insensitive tokens:** `Abu Abbas` → `ABBAS, Abu` = 100 (`exact_token_set`).
- **Legal suffixes & stopwords ignored:** `LLC`, `INC`, `LTD`, `CORP`, `PLC`, `SA`, `AG`, `GMBH`, `PJSC`, `OOO`, `PAO`, … and `THE`, `OF`, `AND`, `FOR` are stripped before token matching, so `Sberbank of Russia PJSC` → `SBERBANK`, `RUSSIA`.
- **Typos & initials tolerated:** `Vladmir Vladimirovich` → `PUTIN, Vladimir Vladimirovich` = 84 (`MANUAL_REVIEW`); `V. Putin` → 80.
- **Single-letter trap avoided:** a listed single-letter token (`A` in `A WEE TRADING`) never matches a longer query token (`ACME`), so `Acme Trading LLC` is `CLEAR`.
- **Aliases:** matched against `alt.csv` (`aka` / `fka` / `nka`) unless `include_aliases: false`; hits report `matched_name`, `matched_alias`, `alias_type`, `alias_count`, `aliases_sample`.

## Request parameters

### `POST /v1/screen`

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `name` | string (required) | — | Person / company / vessel / aircraft / alias / crypto address / 7-digit IMO / call sign (max 300 chars) |
| `entity_type` | string | — | Optional SDN type filter: `individual`, `entity`, `vessel`, `aircraft` |
| `program` | string | — | Optional OFAC program filter — exact code or prefix (`RUSSIA-EO14024`, `SDGT`, `DPRK`, `IRAN` matches `IRAN-*`) |
| `min_score` | int 0–100 | 60 | Minimum `match_score` for a hit to be returned |
| `limit` | int 1–25 | 5 | Matches returned (default 5; `match_count` reports the total) |
| `include_aliases` | bool | true | Match SDN aliases as well as the primary name |

### `POST /v1/batch-screen`

`names` — array of 1–50 strings (each max 300 chars) plus the shared filters `entity_type`, `program`, `min_score` (60), `limit` (per name, default 3, max 25), `include_aliases`. Results are returned in input order with a `summary` (`total_screened`, `block_and_escalate`, `manual_review`, `clear`, `with_matches`, `max_match_score`).

### `GET /v1/programs?q=`

Lists every OFAC program code in the loaded SDN list with `entry_count`, `family` (`IRAN` for `IRAN-EO13902`) and a plain-language `label` where known; `q` filters by case-insensitive substring on code or label. Use these codes as the `program` filter.

## Response highlights

Per match:

- `ent_num`, `sdn_name`, `sdn_type`, `programs[]`, `title`
- `match_score` (0–100), `match_type` (`exact_normalized` / `exact_token_set` / `exact_token_subset` / `fuzzy_token_weighted` / `digital_currency_address` / `imo_number` / `call_sign`)
- `matched_name`, `matched_alias`, `alias_type`, `score_breakdown` (`token_dice`, `query_coverage`, `matched_tokens[]`, `score_before_floor`, `method`)
- `call_sign`, `vessel_type`, `vessel_flag`, `vessel_owner`, `imo_number`, `digital_currency_addresses[]`
- `alias_count`, `aliases_sample[]`, `remarks` (DOB, POB, nationality, vessel/aircraft details — base + extended)
- `official_profile_url` (`https://sanctionssearch.ofac.treas.gov/Details.aspx?id=<ent_num>`)

Top level: `query` (normalized name + tokens), `screening_decision`, `decision_guidance`, `decision_rationale[]`, `top_match_score`, `match_count`, `matches_returned`, `matches_truncated`, `matches[]`, `list_meta`, `screening_model`, `evidence` (`candidates_scored`, `candidates_truncated`, `identifier_hits`, `sources_checked`, `sources_failed`, `file_requests`), `disclaimer`.

## Quick start

```bash
cd monetization_2500/rapidapi-08-ofac-screening
python3 -m pip install -r requirements-dev.txt

# tests (48 mocked/unit + 5 live OFAC smoke)
python3 -m pytest -q
python3 -m pytest -q -m "not live"      # offline (mocked)

# run locally
uvicorn app.main:app --reload --port 8000
curl -s http://127.0.0.1:8000/health

curl -s -X POST http://127.0.0.1:8000/v1/screen \
  -H 'Content-Type: application/json' \
  -d '{"name": "Vladimir Putin"}'

curl -s -X POST http://127.0.0.1:8000/v1/batch-screen \
  -H 'Content-Type: application/json' \
  -d '{"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"]}'

curl -s 'http://127.0.0.1:8000/v1/programs?q=iran'

# regenerate docs/openapi.json + docs/SAMPLE_OUTPUT.md from live OFAC data (runs pytest too)
python3 scripts/build_docs.py
```

> The first request after a cold start downloads ~7 MB of OFAC CSVs (three files; serial) and builds the in-memory index (~1 s build). In this environment the cold fetch took ~30 s; afterwards requests are ~10–50 ms until the TTL expires. On Render's free tier the instance also sleeps after ~15 min idle.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `OFAC_USER_AGENT` | `ofac-screening-api/1.0 (tehygh@gmail.com)` | Declarative User-Agent sent to the Treasury download endpoints — set your own contact before going live |
| `OFAC_CACHE_TTL_SECONDS` | 3600 | TTL for the downloaded CSV files and the built SDN index (0 disables caching) |
| `OFAC_SDN_URL` / `OFAC_ALT_URL` / `OFAC_COMMENTS_URL` | official Treasury URLs | Optional overrides of the download URLs |
| `RAPIDAPI_PROXY_SECRET` | unset | When set, business endpoints require the matching `X-RapidAPI-Proxy-Secret` header (401 otherwise); `/health` stays open |

## Deploy (Render free / Docker)

- `render.yaml` included: service `ofac-screening-api`, Python 3.12, health check `/health`, `RAPIDAPI_PROXY_SECRET` sync:false, `OFAC_CACHE_TTL_SECONDS` 3600.
- `Dockerfile` included (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
- After deploy: confirm `GET /health` → `{"status":"ok"}`, then import `docs/openapi.json` (or the deployed `/openapi.json`) into API.market / RapidAPI / Zyla. See `API_MARKET_LISTING.md` and `RAPIDAPI_LISTING.md` for copy-paste listing text and the full publish checklist.

## Honest limits

- **OFAC SDN list only.** This screening does not cover OFAC non-SDN / consolidated lists (SSI, NS-CMIC, etc.), the BIS Entity List, UK OFSI, the EU consolidated list or the UN list. Screen against those separately where your compliance program requires it.
- **Lexical matching only.** The API does not take dates of birth, nationalities, addresses or document numbers — a hit is a **candidate match** that must be verified against the official OFAC record linked in `official_profile_url` (DOB, POB, nationality, identifiers) before any block, freeze or rejection decision. `decision_guidance` says so for every band.
- **List freshness.** The index refreshes on `OFAC_CACHE_TTL_SECONDS` (default 1 h) on the next request after expiry. Treasury publishes SDN updates on its own schedule; `list_meta.last_modified` / `published_date` show which publication was used. The legacy `sdnlist.txt` URL is retired (404); this service uses the official CSV exports.
- **`sdn_comments.csv`** holds the continuation of truncated `Remarks` for ~36 entries; if that file fails, screening continues (`list_meta.partial: true`) but ~540 extra crypto addresses are not indexed.
- Informational compliance aid only — not legal advice and not a determination of sanctions liability. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury.

## Project layout

```
app/main.py           FastAPI app, 5 routes, optional proxy-secret guard, error mapping
app/screening.py      OFAC CSV parsing, SDN index (token/trigram/address/IMO/call-sign), fuzzy matcher, decisions, core functions
app/schemas.py        Pydantic v2 request models with examples
app/sources.py        OFAC CSV download client (TTL cache, retries, User-Agent)
scripts/build_docs.py Regenerate docs/openapi.json + docs/SAMPLE_OUTPUT.md
tests/test_api.py     48 mocked/unit + 5 live tests
tests/fixtures/       Trimmed live OFAC captures (sdn_sample.csv, alt_sample.csv, comments_sample.csv)
docs/openapi.json     Static OpenAPI 3.1 (stable operationIds)
docs/SAMPLE_OUTPUT.md Real live responses for every endpoint
API_MARKET_LISTING.md / RAPIDAPI_LISTING.md  Listing copy + publish checklist
render.yaml / Dockerfile / requirements*.txt
```
