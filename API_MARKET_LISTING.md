# API.market Listing — US Sanctions & OFAC SDN Screening API

> Status (2026-12-26): **Approved · Published · LIVE on API.market** (approved 2026-12-25) — https://api.market/store/workflowrefugee/ofac-sanctions-screening. Plans: **Free** $0 · 50 calls (HARD) · **Pro** $19/mo · 1,000 · **Ultra** $49/mo · 5,000 · **Pay-as-you-go** $0.0228/call. Gateway base: `https://prod.api.market/api/v1/workflowrefugee/ofac-sanctions-screening` (header `x-api-market-key`) · MCP: `https://prod.api.market/api/mcp/workflowrefugee/ofac-sanctions-screening` · Health: https://ofac-sanctions-screening-api.onrender.com/health · Catalog: https://tehygh-hue.github.io/b2b-api-mcp-hub/#ofac-sanctions-screening

English listing copy for API.market (20% fee, same-day payout, auto-generated MCP endpoint from OpenAPI).

## Listing fields

| Field | Value |
| --- | --- |
| **Name** | US Sanctions & OFAC SDN Screening API |
| **Tagline** | Fuzzy-screen people, companies, vessels, aircraft and crypto wallets against the official U.S. Treasury OFAC SDN list — 0–100 match score, instant screening decision, MCP-ready |
| **Category** | Finance / Compliance (secondary: Data, Business, Developer Tools) |
| **Tags** | ofac, sdn, sanctions, sanctions-screening, sanctions-list, aml, kyc, compliance, fintech, treasury, fuzzy-matching, watchlist, crypto-address, digital-currency, vessel, imo, aircraft, risk, ai-agent, mcp |
| **OpenAPI spec** | `docs/openapi.json` (OpenAPI 3.1, stable operationIds) |
| **Base URL for listing** | `https://ofac-sanctions-screening-api.onrender.com` |
| **Health check** | `GET /health` |
| **Auth** | API.market managed key — header `x-api-market-key: $API_MARKET_KEY` (key shown in your API.market dashboard) |

## Short description (≤ 160 chars)

Fuzzy-screen names, crypto wallets, IMOs and vessels against the official OFAC SDN list: 0–100 score, decision.

## Long description

**One call screens any counterparty — person, company, vessel, aircraft, alias, crypto wallet address, IMO number or call sign — against the official U.S. Treasury OFAC Specially Designated Nationals (SDN) list, and returns a ranked hit list plus a decision your pipeline or AI agent can branch on.**

US Sanctions & OFAC SDN Screening API reads the official, free, keyless **Treasury OFAC SDN exports** — `sdn.csv` (~19,600 entries), `alt.csv` (~20,000 aka/fka/nka aliases) and `sdn_comments.csv` (extended remarks that hold ~540 extra digital currency addresses) — indexes them in memory and runs a deterministic **fuzzy name matcher** (order-insensitive token matching, Levenshtein token similarity, legal-suffix stripping, alias coverage).

Send a name (or a batch of up to 50) and get back:

- **`match_score` (0–100)** per hit with an auditable `score_breakdown`:
  `round(100 × (0.5 × token_dice + 0.5 × query_coverage))` — exact normalized name / exact token set → **100**, exact token subset → at least **94**.
- **`screening_decision`** — `BLOCK_AND_ESCALATE` (top score ≥ 85), `MANUAL_REVIEW` (65–84), `CLEAR` (no hit ≥ 65 or none ≥ `min_score`), plus `decision_guidance` and `decision_rationale`.
- **`programs`** — OFAC sanctions program codes on the entry (`RUSSIA-EO14024`, `SDGT`, `IRAN-EO13902`, `DPRK4`, `CYBER2`, `GLOMAG`, `NPWMD`, …) with an optional `program` filter (exact code or prefix such as `IRAN`).
- **`matched_name` / `matched_alias` / `alias_type`** — whether the hit came from the primary name or an `aka` / `fka` / `nka` alias, plus `aliases_sample` and `alias_count`.
- **Identifier exact matches (score 100)** — digital currency (crypto wallet) addresses (`XBT`, `ETH`, `TRX`, `USDT`, …), vessel IMO numbers (7 digits) and vessel/aircraft call signs → `match_type: digital_currency_address | imo_number | call_sign`.
- **`official_profile_url`** — direct link to the OFAC Sanctions List Search record (`https://sanctionssearch.ofac.treas.gov/Details.aspx?id=<ent_num>`), plus `remarks` (DOB, POB, nationality, vessel/aircraft details) and `ent_num`.
- **`list_meta`** — which SDN publication was screened: `last_modified`, `published_date`, `fetched_at`, `index_built_at`, entry/alias/program/address counts, cache age and TTL, `partial` / `sources_failed`.
- **Batch screening** — `POST /v1/batch-screen` screens up to **50 names** per call with per-name matches and a summary (`block_and_escalate`, `manual_review`, `clear`).

### Endpoints

| Method | Path | operationId (MCP tool name) | What it does |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| POST | `/v1/screen` | `ofac_screen` | Screen one name / crypto address / IMO number / call sign |
| POST | `/v1/batch-screen` | `ofac_batch_screen` | Screen up to 50 names in one call |
| GET | `/v1/programs` | `ofac_programs` | OFAC sanctions programs with entry counts + SDN list metadata |

### MCP-ready (AI agents can call and pay per call)

The OpenAPI spec uses stable `operationId`s, complete JSON schemas and rich descriptions, so API.market can auto-generate an MCP endpoint (Streamable HTTP). The operations become these MCP tools:

| MCP tool | Input |
| --- | --- |
| `ofac_screen` | `{name, entity_type?, program?, min_score?, limit?, include_aliases?}` |
| `ofac_batch_screen` | `{names: string[1..50], entity_type?, program?, min_score?, limit?, include_aliases?}` |
| `ofac_programs` | `{q?}` |
| `health_check` | none |

Suggested MCP tool description overrides (if API.market lets you edit them):

> **ofac_screen** — Fuzzy-screen a person, company, vessel, aircraft, alias, crypto wallet address, 7-digit vessel IMO number or call sign against the official U.S. Treasury OFAC SDN list. Returns screening_decision (BLOCK_AND_ESCALATE ≥ 85, MANUAL_REVIEW 65–84, CLEAR), top match_score 0–100 with score_breakdown, ranked matches with OFAC program codes, matched alias, official OFAC profile link, remarks, list_meta (SDN last_modified/published_date) and evidence. Optional filters: entity_type, program (e.g. RUSSIA-EO14024, IRAN, DPRK), min_score, limit, include_aliases.

> **ofac_batch_screen** — Screen 1–50 names against the official OFAC SDN list in one call (shared entity_type/program/min_score/limit filters). Returns per-name screening_decision and ranked matches in input order plus summary counts (block_and_escalate, manual_review, clear).

> **ofac_programs** — List OFAC sanctions programs in the loaded SDN list with entry counts, family and labels (optional `q` substring filter), plus SDN list metadata (last_modified, published_date, counts, cache TTL).

Every response is a self-describing JSON envelope: `api_version`, `service`, `endpoint`, `request_id`, `generated_at`, then `query`, the results, `list_meta`, `screening_model`, `evidence` and `disclaimer`. No state is stored between calls and no login is needed.

## Pricing plans (API.market)

| Plan | Price | Quota | Notes |
| --- | --- | --- | --- |
| **Free trial** | $0 | 50 calls / 7 days (HARD) | Evaluation, single-name screens |
| **Pro** | $19 / mo | 1,000 requests / month | KYC / onboarding pipelines, small watchlists (batch counts as 1 request) |
| **Ultra** | $49 / mo | 5,000 requests / month | Payment / trade-finance screening, agent pipelines, bulk counterparty lists |
| **Pay-as-you-go** | $0.0228 / call | metered | No monthly commitment |

Suggested rate limit: Free 1 req/s, Pro/Ultra 5 req/s.

## Example requests

### Screen an individual — "Vladimir Putin"

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "x-api-market-key: $API_MARKET_KEY" \
  -d '{"name": "Vladimir Putin"}'
```

### Screen a company name (legal suffix tolerated) — "Sberbank of Russia PJSC"

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "x-api-market-key: $API_MARKET_KEY" \
  -d '{"name": "Sberbank of Russia PJSC", "limit": 3}'
```

### Screen a crypto wallet address

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "x-api-market-key: $API_MARKET_KEY" \
  -d '{"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"}'
```

### Screen a vessel by IMO number

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "x-api-market-key: $API_MARKET_KEY" \
  -d '{"name": "7406784", "entity_type": "vessel"}'
```

### Batch-screen counterparties (up to 50)

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/batch-screen" \
  -H "Content-Type: application/json" \
  -H "x-api-market-key: $API_MARKET_KEY" \
  -d '{"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"]}'
```

### List OFAC programs + SDN list metadata

```bash
curl "https://ofac-sanctions-screening-api.onrender.com/v1/programs?q=iran" \
  -H "x-api-market-key: $API_MARKET_KEY"
```

> Verified 2026-12-26: the API.market gateway reads the key from the `x-api-market-key` header (an unauthenticated call returns HTTP 400 `No x-api-market-key or x-magicapi-key defined in headers`). The service itself only checks the optional `X-RapidAPI-Proxy-Secret` header when `RAPIDAPI_PROXY_SECRET` is set, so the same deployment works behind both marketplaces.

## Sample response excerpt (`POST /v1/screen`, "Vladimir Putin")

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "34677950f782",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "name": "Vladimir Putin",
    "normalized_name": "VLADIMIR PUTIN",
    "query_tokens": ["VLADIMIR", "PUTIN"],
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 5,
    "include_aliases": true
  },
  "screening_decision": "BLOCK_AND_ESCALATE",
  "decision_guidance": "Strong potential match to the OFAC SDN list. Do not proceed with the transaction; escalate to a compliance officer, verify the match (DOB, nationality, address, identifiers) against the official OFAC record, and hold until cleared.",
  "decision_rationale": [
    "Top match 'PUTIN, Vladimir Vladimirovich' (ent_num 35096) scored 100/100 via exact_token_set on alias 'PUTIN, Vladimir'; programs: RUSSIA-EO14024.",
    "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
  ],
  "top_match_score": 100,
  "match_count": 1,
  "matches_returned": 1,
  "matches_truncated": false,
  "matches": [
    {
      "ent_num": "35096",
      "sdn_name": "PUTIN, Vladimir Vladimirovich",
      "sdn_type": "individual",
      "programs": ["RUSSIA-EO14024"],
      "title": "President of the Russian Federation",
      "match_score": 100,
      "match_type": "exact_token_set",
      "matched_name": "PUTIN, Vladimir",
      "matched_alias": true,
      "alias_type": "aka",
      "score_breakdown": {
        "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
        "token_dice": 0.0,
        "query_coverage": 0.0,
        "matched_tokens": [],
        "method": "exact_token_set",
        "score_before_floor": 100.0
      },
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 1,
      "aliases_sample": ["PUTIN, Vladimir"],
      "remarks": "DOB 07 Oct 1952; POB Leningrad, Russia; nationality Russia; citizen Russia; Gender Male; Secondary sanctions risk: See Section 11 of Executive Order 14024.; President of the Russian Federation.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {"individual": 7603, "entity": 10133, "vessel": 1556, "aircraft": 343},
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.0,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3600.0
  },
  "evidence": {
    "candidates_scored": 120,
    "candidates_truncated": false,
    "identifier_hits": 0,
    "sources_checked": ["sdn.csv", "alt.csv", "sdn_comments.csv"],
    "sources_failed": [],
    "file_requests": 3
  }
}
```

Sample response excerpt (`POST /v1/screen`, crypto wallet address):

```json
{
  "endpoint": "screen",
  "query": {"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81", "min_score": 60, "limit": 5},
  "screening_decision": "BLOCK_AND_ESCALATE",
  "top_match_score": 100,
  "matches": [
    {
      "ent_num": "4632",
      "sdn_name": "BANK MARKAZI JOMHOURI ISLAMI IRAN",
      "sdn_type": "entity",
      "programs": ["IRAN", "SDGT", "IRGC", "IFSR"],
      "match_score": 100,
      "match_type": "digital_currency_address",
      "matched_name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81",
      "matched_alias": false,
      "digital_currency_addresses": [
        {"currency": "TRX", "address": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"},
        {"currency": "TRX", "address": "TTiDLWE6fZK8okMJv6ijg42yrH6W2pjSr9"}
      ],
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=4632"
    }
  ]
}
```

Sample response excerpt (`POST /v1/screen`, typo "Vladmir Vladimirovich" → `MANUAL_REVIEW`):

```json
{
  "screening_decision": "MANUAL_REVIEW",
  "top_match_score": 84,
  "matches": [
    {
      "ent_num": "28350",
      "sdn_name": "NEMTSEV, Vladimir Vladimirovich",
      "match_score": 84,
      "match_type": "fuzzy_token_weighted",
      "score_breakdown": {
        "token_dice": 0.75,
        "query_coverage": 0.9375,
        "matched_tokens": [
          {"query_token": "VLADIMIROVICH", "list_token": "VLADIMIROVICH", "similarity": 1.0},
          {"query_token": "VLADMIR", "list_token": "VLADIMIR", "similarity": 0.875}
        ],
        "method": "fuzzy_token_weighted",
        "score_before_floor": 84.38
      }
    }
  ]
}
```

Full real responses for every endpoint: `docs/SAMPLE_OUTPUT.md`.

## Screening model (v1.0)

```
match_score = round(100 × (0.5 × token_dice + 0.5 × query_coverage))

  token_similarity(a,b) = 1 − levenshtein(a,b) / max(len(a), len(b))   (below 0.70 → 0; initials → 0.60)
  token_dice     = (Σ best token similarity for query tokens + Σ for listed tokens) / (|q| + |c|)
  query_coverage = Σ best token similarity for query tokens / |q|
  exact normalized name or exact token set → 100
  all query tokens exact-match a subset of the listed name's tokens → at least 94

screening_decision:  BLOCK_AND_ESCALATE ≥ 85 · MANUAL_REVIEW 65–84 · CLEAR < 65 (or none ≥ min_score)
identifier exact hits (digital currency address, IMO number, call sign) → 100
```

- **Legal forms & stopwords stripped:** `LLC`, `INC`, `LTD`, `CORP`, `PLC`, `SA`, `AG`, `GMBH`, `PJSC`, `OOO`, `PAO`, … and `THE`, `OF`, `AND`, `FOR` are ignored in token matching.
- **Order-insensitive:** `Abu Abbas` → `ABBAS, Abu` = 100 (`exact_token_set`); `Vladimir Putin` → `PUTIN, Vladimir Vladimirovich` = 94 (`exact_token_subset`).
- **Typos/initials tolerated:** `Vladmir Vladimirovich` → 84 (`MANUAL_REVIEW`), `V. Putin` → 80.
- **No single-letter noise:** a listed single-letter token (`A` in `A WEE TRADING`) never matches a longer query token (`ACME`), so `Acme Trading LLC` is `CLEAR`.
- `limit` truncates the returned list; `match_count` reports the total above `min_score`.

### What it can and cannot do (be honest with buyers)

- **Covers the OFAC SDN list only** — not OFAC non-SDN / consolidated lists, the BIS Entity List, UK OFSI, the EU consolidated list or the UN list. Screen against those separately where your program requires it.
- **Lexical matching only.** The caller does not supply dates of birth, nationalities, addresses or document numbers, so a hit is a **candidate match** to verify against the official OFAC record (`official_profile_url` is in every hit: DOB, POB, nationality, identifiers) before any block, freeze or rejection decision. `decision_guidance` states this in every response.
- **List freshness:** the SDN files are downloaded once per `OFAC_CACHE_TTL_SECONDS` (default 1 h); `list_meta.last_modified` / `published_date` show which publication was used. The legacy `sdnlist.txt` URL is retired (404); this service uses the official CSV exports.
- Market/agent scanning: `POST /v1/batch-screen` accepts 1–50 names per call.
- Informational compliance aid only — not legal advice and not a determination of sanctions liability. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury.

## Error codes

| HTTP | Meaning |
| --- | --- |
| 200 | OK |
| 401 | Missing/invalid `X-RapidAPI-Proxy-Secret` (only when `RAPIDAPI_PROXY_SECRET` is set on the server) |
| 422 | Invalid input: missing/blank `name`, `entity_type` not in `individual|entity|vessel|aircraft`, unknown `program` filter, `min_score`/`limit` out of range, `names` empty/blank or more than 50 entries, name without letters/digits |
| 503 | OFAC download unreachable / HTTP error / unparseable response (check outbound network and `OFAC_USER_AGENT`) |

## API.market publish checklist

1. Deploy the service (Render free — `render.yaml` included — or Docker) and confirm `GET /health` → `{"status":"ok"}`.
2. Confirm a first `POST /v1/screen` call builds the index (cold fetch ~30 s here, ~1 s index build) and returns `list_meta.last_modified` / `published_date`.
3. Set `OFAC_USER_AGENT` to a descriptive agent string with your contact email before going live.
4. In API.market dashboard: **Create API → Import from OpenAPI** and upload `docs/openapi.json` (or paste the deployed `/openapi.json`).
5. Set base URL to `https://<service>` and configure auth as API.market requires.
6. Check that API.market auto-generated the MCP endpoint and exposes the 4 tools (`health_check`, `ofac_screen`, `ofac_batch_screen`, `ofac_programs`).
7. Create the plans (Free trial $0 · 50 calls / 7 days HARD limit · Pro $19 1,000/mo · Ultra $49 5,000/mo).
8. Test an end-to-end call through the marketplace and through the MCP endpoint.

## Notes

- **Stateless / no retention:** requests are processed in memory only. OFAC CSV files and the built SDN index are cached in-process for `OFAC_CACHE_TTL_SECONDS` (default 3600 s).
- **Render free tier:** sleeps after ~15 min idle; first call can take ~30–60 s to wake and rebuild the index.
- **Be polite to Treasury:** the client is sequential (3 small CSV downloads per TTL), sends a declarative `User-Agent`, and retries transient 5xx up to twice before returning 503.
- **Not affiliated** with the U.S. Department of the Treasury. OFAC SDN data is public domain; this product adds normalization, fuzzy matching, decisions, identifier extraction and agent-ready JSON.
