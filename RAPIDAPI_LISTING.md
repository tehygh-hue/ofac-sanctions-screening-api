# RapidAPI Listing — US Sanctions & OFAC SDN Screening API

Copy-paste copy for the RapidAPI Hub listing form. Everything below is English (buyer-facing).

## Listing fields

| Field | Value |
| --- | --- |
| **API Name** | US Sanctions & OFAC SDN Screening API |
| **Title (≤ 50 chars)** | OFAC SDN Sanctions Screening API |
| **One-line summary** | Fuzzy-screen people, companies, vessels, aircraft and crypto wallets against the official OFAC SDN list — 0–100 match score, decision (MCP-ready) |
| **Category** | Finance → Compliance & AML (secondary: Business, Data & Analytics) |
| **Tags / keywords** | ofac, sdn, sanctions, sanctions screening, sanctions list, aml, kyc, compliance, fintech, treasury, fuzzy matching, watchlist, crypto address, digital currency, vessel, imo, aircraft, risk, mcp |
| **Base URL** | `https://ofac-sanctions-screening-api.onrender.com` |
| **OpenAPI import** | Upload `docs/openapi.json` (RapidAPI → Add API → Import OpenAPI) |
| **Auth** | API Key (RapidAPI managed: `X-RapidAPI-Key` + `X-RapidAPI-Host`) |
| **Proxy secret** | Optional `X-RapidAPI-Proxy-Secret` (set `RAPIDAPI_PROXY_SECRET` on the server and the same value in RapidAPI's Secret Headers) |
| **Health check** | `GET /health` → `{"status":"ok"}` |

## Short description (≤ 160 chars)

Fuzzy-screen names, crypto wallets, IMOs and vessels against the official OFAC SDN list: 0–100 score, decision.

## Long description (Markdown for the listing page)

**Screen any counterparty — person, company, vessel, aircraft, alias, crypto wallet address, IMO number or call sign — against the official U.S. Treasury OFAC Specially Designated Nationals (SDN) list, and get a ranked hit list plus an instant screening decision.**

US Sanctions & OFAC SDN Screening API reads the official, free, keyless **Treasury OFAC SDN exports** (`sdn.csv`, `alt.csv`, `sdn_comments.csv`), indexes them in memory and runs a deterministic **fuzzy name matcher** built for KYC/AML onboarding, payment screening, trade-finance checks, marketplaces and AI agents:

- **`POST /v1/screen`** — send `name` (plus optional `entity_type`, `program`, `min_score`, `limit`, `include_aliases`) and get back:
  - **`screening_decision`** — `BLOCK_AND_ESCALATE` (top `match_score` ≥ 85), `MANUAL_REVIEW` (65–84), `CLEAR` (no hit ≥ 65 or none ≥ `min_score`), with `decision_guidance` and `decision_rationale`
  - **`match_score` (0–100)** per hit with an auditable `score_breakdown` — order-insensitive token matching, Levenshtein token similarity, legal-suffix stripping; exact name / exact token set → 100, exact token subset → at least 94
  - **`programs`** — OFAC program codes on the entry (`RUSSIA-EO14024`, `SDGT`, `IRAN-EO13902`, `DPRK4`, `CYBER2`, `GLOMAG`, `NPWMD`, …)
  - **`matched_name` / `matched_alias` / `alias_type`** — primary name or `aka` / `fka` / `nka` alias, plus `aliases_sample`, `alias_count`
  - **Identifier exact matches (score 100)** — digital currency (crypto wallet) addresses (`XBT`, `ETH`, `TRX`, `USDT`, …), vessel IMO numbers (7 digits) and vessel/aircraft call signs → `match_type: digital_currency_address | imo_number | call_sign`
  - **`official_profile_url`** — link to the OFAC Sanctions List Search record, plus `remarks` (DOB, POB, nationality, vessel/aircraft details) and `ent_num`
  - **`list_meta`** — SDN list `last_modified`, `published_date`, `fetched_at`, `index_built_at`, counts, cache TTL, `partial` / `sources_failed`
- **`POST /v1/batch-screen`** — screen **1–50 names** per call in input order with per-name decisions and a summary (`block_and_escalate`, `manual_review`, `clear`).
- **`GET /v1/programs`** — every OFAC program code in the loaded SDN list with `entry_count`, `family` and a label (optional `q` substring filter) + SDN list metadata.

### Requests

| Endpoint | operationId | Body (key fields) |
| --- | --- | --- |
| `GET /health` | `health_check` | — |
| `POST /v1/screen` | `ofac_screen` | `name` (required, max 300), `entity_type` (`individual|entity|vessel|aircraft`), `program` (code or prefix), `min_score` (default 60), `limit` (default 5, max 25), `include_aliases` (default true) |
| `POST /v1/batch-screen` | `ofac_batch_screen` | `names` (1–50 strings), plus shared `entity_type`, `program`, `min_score`, `limit` (default 3, max 25), `include_aliases` |
| `GET /v1/programs` | `ofac_programs` | query `q` (optional substring on code or label) |

### Screening model (v1.0, auditable)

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

- **Legal forms & stopwords stripped:** `LLC`, `INC`, `LTD`, `CORP`, `PLC`, `SA`, `AG`, `GMBH`, `PJSC`, `OOO`, `PAO`, … and `THE`, `OF`, `AND`, `FOR` are ignored in token matching — `Sberbank of Russia PJSC` matches `SBERBANK OF RUSSIA` (100, alias) and `PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA` (94, primary subset).
- **Order-insensitive:** `Abu Abbas` → `ABBAS, Abu` = 100; `Vladimir Putin` → `PUTIN, Vladimir Vladimirovich` = 94 (exact token subset).
- **Typos/initials tolerated:** `Vladmir Vladimirovich` → 84 (`MANUAL_REVIEW`); `V. Putin` → 80.
- **No single-letter noise:** a listed single-letter token (`A` in `A WEE TRADING`) never matches a longer query token (`ACME`), so `Acme Trading LLC` is `CLEAR`.
- **Exact identifiers:** `TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81` → `BANK MARKAZI JOMHOURI ISLAMI IRAN` (100, `digital_currency_address`); `7406784` → `EBANO` (100, `imo_number`).
- `limit` truncates the returned list; `match_count` reports the total above `min_score`.

### What it can and cannot do (be honest with buyers)

- **Covers the OFAC SDN list only** — not OFAC non-SDN / consolidated lists, the BIS Entity List, UK OFSI, the EU consolidated list or the UN list. Screen against those separately where your program requires it.
- **Lexical matching only.** The caller does not supply dates of birth, nationalities, addresses or document numbers, so a hit is a **candidate match** to verify against the official OFAC record (`official_profile_url` is in every hit) before any block, freeze or rejection decision. `decision_guidance` states this in every response.
- **List freshness:** SDN files are downloaded once per `OFAC_CACHE_TTL_SECONDS` (default 1 h); `list_meta.last_modified` / `published_date` show which publication was used. The legacy `sdnlist.txt` URL is retired (404); this service uses the official CSV exports.
- Informational compliance aid only — not legal advice and not a determination of sanctions liability. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury.

## Endpoints

| Method | Path | operationId | Description |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| POST | `/v1/screen` | `ofac_screen` | Screen one name / crypto address / IMO number / call sign against the OFAC SDN list |
| POST | `/v1/batch-screen` | `ofac_batch_screen` | Screen up to 50 names in one call |
| GET | `/v1/programs` | `ofac_programs` | OFAC sanctions programs with entry counts + SDN list metadata |

## Pricing plans (RapidAPI)

| Plan | Price | Quota | Notes |
| --- | --- | --- | --- |
| **Free** | $0 / mo | 20 requests / month | Evaluation, single-name screens |
| **Pro** | $19 / mo | 1,000 requests / month | KYC / onboarding pipelines, small watchlists (batch counts as 1 request) |
| **Ultra** | $49 / mo | 5,000 requests / month | Payment / trade-finance screening, agent pipelines, bulk counterparty lists |

Suggested RapidAPI settings: hard quota per plan (no pay-per-request overage), Free plan rate limit 1 request/second, Pro/Ultra 5 requests/second.

## Example requests

### 1) Screen an individual — "Vladimir Putin"

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: ofac-screening-api.p.rapidapi.com" \
  -d '{"name": "Vladimir Putin"}'
```

### 2) Screen a company with legal suffix — "Sberbank of Russia PJSC"

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: ofac-screening-api.p.rapidapi.com" \
  -d '{"name": "Sberbank of Russia PJSC", "limit": 3}'
```

### 3) Screen a crypto wallet address

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: ofac-screening-api.p.rapidapi.com" \
  -d '{"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"}'
```

### 4) Screen a vessel by IMO number

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/screen" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: ofac-screening-api.p.rapidapi.com" \
  -d '{"name": "7406784", "entity_type": "vessel"}'
```

### 5) Batch-screen counterparties (up to 50)

```bash
curl -X POST "https://ofac-sanctions-screening-api.onrender.com/v1/batch-screen" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: ofac-screening-api.p.rapidapi.com" \
  -d '{"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"]}'
```

### 6) OFAC programs + SDN list metadata

```bash
curl "https://ofac-sanctions-screening-api.onrender.com/v1/programs" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: ofac-screening-api.p.rapidapi.com"
```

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
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "partial": false,
    "sources_failed": [],
    "cache_ttl_seconds": 3600.0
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

Sample response excerpt (`POST /v1/batch-screen`, 3 names):

```json
{
  "endpoint": "batch_screen",
  "query": {"count": 3, "entity_type": null, "program": null, "min_score": 60, "limit": 3, "include_aliases": true},
  "summary": {
    "total_screened": 3,
    "block_and_escalate": 2,
    "manual_review": 0,
    "clear": 1,
    "with_matches": 2,
    "max_match_score": 100,
    "matches_total": 4
  },
  "results": [
    {"name": "Vladimir Putin", "screening_decision": "BLOCK_AND_ESCALATE", "top_match_score": 100, "match_count": 1, "matches": [{"ent_num": "35096", "sdn_name": "PUTIN, Vladimir Vladimirovich", "match_score": 100}]},
    {"name": "Gazprombank", "screening_decision": "BLOCK_AND_ESCALATE", "top_match_score": 94, "match_count": 3, "matches": [{"ent_num": "17016", "sdn_name": "GAZPROMBANK JOINT STOCK COMPANY", "match_score": 94}]},
    {"name": "Acme Trading LLC", "screening_decision": "CLEAR", "top_match_score": 0, "match_count": 0, "matches": []}
  ]
}
```

Full real responses for every endpoint: `docs/SAMPLE_OUTPUT.md`.

## Error codes

| HTTP | Meaning |
| --- | --- |
| 200 | OK |
| 401 | Missing/invalid `X-RapidAPI-Proxy-Secret` (only when `RAPIDAPI_PROXY_SECRET` is set on the server) |
| 422 | Invalid input: missing/blank `name`, `entity_type` not in `individual|entity|vessel|aircraft`, unknown `program` filter, `min_score`/`limit` out of range, `names` empty/blank or more than 50 entries, name without letters/digits |
| 503 | OFAC download unreachable / HTTP error / unparseable response (check outbound network and `OFAC_USER_AGENT`) |

## RapidAPI publish checklist

1. Deploy the service (Render free — `render.yaml` included — or Docker) and confirm `GET /health` → `{"status":"ok"}`.
2. Confirm a first `POST /v1/screen` call builds the index (cold fetch ~30 s here, ~1 s index build) and returns `list_meta.last_modified` / `published_date`.
3. Set `OFAC_USER_AGENT` to a descriptive agent string with your contact email before going live.
4. In RapidAPI Studio: **Add API → Import OpenAPI** and upload `docs/openapi.json` (or paste the deployed `/openapi.json`).
5. Set the base URL to `https://<service>` (RapidAPI proxies it; the host becomes `<name>.p.rapidapi.com`).
6. Set auth to API Key (`X-RapidAPI-Key`); optionally set `RAPIDAPI_PROXY_SECRET` and the matching `X-RapidAPI-Proxy-Secret` Secret Header.
7. Create the plans (Free 20/mo · Pro $19 1,000/mo · Ultra $49 5,000/mo) with hard quotas and rate limits.
8. Test all four operations through the RapidAPI gateway.

## Notes

- **Stateless / no retention:** requests are processed in memory only. OFAC CSV files and the built SDN index are cached in-process for `OFAC_CACHE_TTL_SECONDS` (default 3600 s).
- **Render free tier:** sleeps after ~15 min idle; first call can take ~30–60 s to wake and rebuild the index.
- **Be polite to Treasury:** the client is sequential (3 small CSV downloads per TTL), sends a declarative `User-Agent`, and retries transient 5xx up to twice before returning 503.
- **Not affiliated** with the U.S. Department of the Treasury. OFAC SDN data is public domain; this product adds normalization, fuzzy matching, decisions, identifier extraction and agent-ready JSON.
