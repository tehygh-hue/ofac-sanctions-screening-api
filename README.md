# US Sanctions & OFAC SDN Screening API

[![API.market · LIVE — Free trial $0](https://img.shields.io/badge/API.market-LIVE%20%C2%B7%20Free%20trial%2050%20calls-3ddc97?style=for-the-badge)](https://api.market/store/workflowrefugee/ofac-sanctions-screening)
[![Render · live](https://img.shields.io/badge/Render-live-3ddc97?style=flat-square)](https://ofac-sanctions-screening-api.onrender.com/health) [![MCP · live](https://img.shields.io/badge/MCP%20endpoint-live-5b9dff?style=flat-square)](https://prod.api.market/api/mcp/workflowrefugee/ofac-sanctions-screening) [![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1-5b9dff?style=flat-square)](https://ofac-sanctions-screening-api.onrender.com/openapi.json)

### 👉 **[Subscribe on API.market — LIVE NOW →](https://api.market/store/workflowrefugee/ofac-sanctions-screening)**

Free $0 (50 calls, HARD cap) · **Pro $19/mo** (1,000 calls) · **Ultra $49/mo** (5,000 calls) · **Pay-as-you-go $0.0228/call**

FastAPI service that fuzzy-screens any counterparty — **individual, company, vessel, aircraft, alias, crypto wallet address, vessel IMO number or call sign** — against the official **U.S. Treasury OFAC Specially Designated Nationals (SDN) list** and returns a ranked hit list with a **`match_score` (0–100)** and an immediate **`screening_decision`** (`BLOCK_AND_ESCALATE` / `MANUAL_REVIEW` / `CLEAR`).

Part of a 12-API micro-B2B line (FastAPI + OpenAPI 3.1). Approved and **live on API.market** (2026-12-25) with an auto-generated **MCP endpoint** (stable `operationId`s in OpenAPI 3.1).

## ⚡ 3-second quick start (copy → run)

### curl — API.market gateway

```bash
# Key from your API.market dashboard (Subscribe → API key); the gateway reads x-api-market-key
curl -s -X POST "https://prod.api.market/api/v1/workflowrefugee/ofac-sanctions-screening/v1/screen" \
  -H "Content-Type: application/json" \
  -H "x-api-market-key: $API_MARKET_KEY" \
  -d '{"name": "V. Putin"}'
```

No key yet? The same FastAPI service answers **keyless on Render** so you can evaluate it in one command (verified 2026-12-26):

```bash
curl -s -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -d '{"name": "V. Putin"}'
```

### Python (3 lines)

```python
import os, requests
r = requests.post("https://prod.api.market/api/v1/workflowrefugee/ofac-sanctions-screening/v1/screen",
                  headers={"x-api-market-key": os.environ["API_MARKET_KEY"]},
                  json={"name": "V. Putin"}).json()
print(r["screening_decision"], r["top_match_score"], r["matches"][0]["sdn_name"])
# -> MANUAL_REVIEW 80 PUTIN, Vladimir Vladimirovich
```

### Node.js 18+ (built-in `fetch`, no dependencies)

```js
const r = await fetch("https://prod.api.market/api/v1/workflowrefugee/ofac-sanctions-screening/v1/screen", {
  method: "POST",
  headers: { "Content-Type": "application/json", "x-api-market-key": process.env.API_MARKET_KEY },
  body: JSON.stringify({ name: "V. Putin" }),
}).then(res => res.json());
console.log(r.screening_decision, r.top_match_score, r.matches[0].sdn_name);
// MANUAL_REVIEW 80 PUTIN, Vladimir Vladimirovich
```

> The keyless Render URL above is the evaluation path. Paid calls go through the API.market gateway (plan quota: Free 50 calls HARD · Pro 1,000/mo · Ultra 5,000/mo · PAYG $0.0228/call). Unauthenticated gateway calls return HTTP 400 `No x-api-market-key or x-magicapi-key defined in headers`.

### MCP (Claude Desktop / Cursor / any MCP client) — LIVE

```
https://prod.api.market/api/mcp/workflowrefugee/ofac-sanctions-screening   (Streamable HTTP)
```

Exposed tools: `ofac_screen`, `ofac_batch_screen`, `ofac_programs`, `health_check`, `service_index`. The MCP endpoint is live (`initialize` + `tools/list` verified 2026-12-26) and tool calls need the API.market key header `x-api-market-key` (add it in your MCP client's header config, or pass it via a remote-MCP bridge such as `mcp-remote`).

## Live response examples (captured 2026-12-26 KST from the running service)

| Input `name` | `screening_decision` | `top_match_score` | Why it matters |
| --- | --- | --- | --- |
| `Vladimir Putin` | **BLOCK_AND_ESCALATE** | 100 | Exact token-set hit on alias `PUTIN, Vladimir` (ent_num 35096, RUSSIA-EO14024) |
| `V. Putin` | **MANUAL_REVIEW** | 80 | Initial + surname — fuzzy hit, sent to manual review (65–84 band), NOT auto-cleared |
| `Владимир Путин` (Cyrillic) | **MANUAL_REVIEW** | 0 | Non-Latin script cannot be safely cleared → manual review + transliteration advice |
| `Acme Trading LLC` | **CLEAR** | 0 | No SDN entry at or above `min_score` 60 (legal suffix `LLC` stripped) |

**Cyrillic / non-Latin homonym — never a false CLEAR** (`"name": "Владимир Путин"`):

```json
{
  "api_version": "1.0.0",
  "endpoint": "screen",
  "request_id": "4abc74e8cbc8",
  "generated_at": "2026-12-25T18:13:08Z",
  "query": { "name": "Владимир Путин", "normalized_name": "ВЛАДИМИР ПУТИН", "query_tokens": ["ВЛАДИМИР", "ПУТИН"], "min_score": 60, "limit": 3, "include_aliases": true },
  "screening_decision": "MANUAL_REVIEW",
  "decision_guidance": "Possible fuzzy match to the OFAC SDN list. Route to manual compliance review; compare identifiers and confirm whether it is a true match or a false positive before proceeding.",
  "decision_rationale": [
    "The query contains non-Latin script characters (for example Cyrillic). The OFAC SDN matcher compares Latin-script names, so a CLEAR result would be unsafe. Route this name to MANUAL_REVIEW and screen the Latin transliteration (for example 'Vladimir Putin' for 'Владимир Путин')."
  ],
  "top_match_score": 0,
  "match_count": 0,
  "matches": []
}
```

**Similar name / initials — MANUAL_REVIEW** (`"name": "V. Putin"`, trimmed to the decision + first match):

```json
{
  "api_version": "1.0.0",
  "endpoint": "screen",
  "request_id": "ba0d50697133",
  "generated_at": "2026-12-25T18:13:27Z",
  "query": { "name": "V. Putin", "normalized_name": "V PUTIN", "query_tokens": ["V", "PUTIN"], "min_score": 60, "limit": 2, "include_aliases": true },
  "screening_decision": "MANUAL_REVIEW",
  "decision_guidance": "Possible fuzzy match to the OFAC SDN list. Route to manual compliance review; compare identifiers and confirm whether it is a true match or a false positive before proceeding.",
  "decision_rationale": [
    "Top match 'PUTIN, Vladimir Vladimirovich' (ent_num 35096) scored 80/100 via fuzzy_token_weighted on alias 'PUTIN, Vladimir'; programs: RUSSIA-EO14024.",
    "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
  ],
  "top_match_score": 80,
  "match_count": 1,
  "matches": [
    {
      "ent_num": "35096",
      "sdn_name": "PUTIN, Vladimir Vladimirovich",
      "sdn_type": "individual",
      "programs": ["RUSSIA-EO14024"],
      "match_score": 80,
      "match_type": "fuzzy_token_weighted",
      "matched_name": "PUTIN, Vladimir",
      "matched_alias": true,
      "score_breakdown": { "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))", "method": "fuzzy_token_weighted", "token_dice": 0.8, "query_coverage": 0.8 },
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
    }
  ]
}
```

**Normal counterparty — CLEAR** (`"name": "Acme Trading LLC"`, trimmed):

```json
{
  "api_version": "1.0.0",
  "endpoint": "screen",
  "request_id": "a4d477aa0b56",
  "generated_at": "2026-12-25T18:13:09Z",
  "query": { "name": "Acme Trading LLC", "normalized_name": "ACME TRADING LLC", "query_tokens": ["ACME", "TRADING"], "min_score": 60, "limit": 3, "include_aliases": true },
  "screening_decision": "CLEAR",
  "decision_guidance": "No OFAC SDN match at or above the review threshold. This is not a guarantee of absence of sanctions risk — rescreen after list updates and check other lists (BIS Entity List, UK OFSI, EU) where required.",
  "decision_rationale": ["No OFAC SDN entry reached the `min_score` floor (60) for this query."],
  "top_match_score": 0,
  "match_count": 0,
  "matches": []
}
```

> Every full response also carries `list_meta` (SDN `published_date` 2026-12-18, 19,635 entries, 20,245 aliases, 1,079 crypto addresses), `screening_model`, `evidence` and `disclaimer`. Examples above are trimmed to the decision fields; `match_score`/`request_id` are from the live run.

## Live deployment & status (2026-12-26)

| Item | Value |
| --- | --- |
| **API.market (buy / subscribe)** | https://api.market/store/workflowrefugee/ofac-sanctions-screening — **Approved · Published · LIVE** (approved 2026-12-25) |
| Gateway base URL | `https://prod.api.market/api/v1/workflowrefugee/ofac-sanctions-screening` (header `x-api-market-key`) |
| MCP endpoint (LIVE) | `https://prod.api.market/api/mcp/workflowrefugee/ofac-sanctions-screening` (Streamable HTTP) |
| Base URL (Render, keyless evaluation) | https://ofac-sanctions-screening-api.onrender.com |
| Health check | https://ofac-sanctions-screening-api.onrender.com/health — HTTP 200 `{"status":"ok", ...}` (verified 2026-12-26) |
| Docs / OpenAPI | https://ofac-sanctions-screening-api.onrender.com/docs · https://ofac-sanctions-screening-api.onrender.com/openapi.json (repo `docs/openapi.json` is canonical — reflected in live `/openapi.json` after the next Render deploy) |
| Catalog / hub | https://tehygh-hue.github.io/b2b-api-mcp-hub/#ofac-sanctions-screening |

### Pricing (API.market, live)

| Plan | Price | Quota | Limit | Notes |
| --- | --- | --- | --- | --- |
| **Free** | $0 | 50 calls | HARD — no overage calls | Evaluation, all 5 endpoints |
| **Pro** | $19 / mo | 1,000 calls / mo | HARD | KYC / onboarding pipelines, small watchlists (batch counts as 1 request) |
| **Ultra** | $49 / mo | 5,000 calls / mo | HARD | Payment / trade-finance screening, agent pipelines, bulk counterparty lists |
| **Pay-as-you-go** | $0.0228 / call | — | metered | No monthly commitment |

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

## Local development & tests

```bash
cd ofac-sanctions-screening-api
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
