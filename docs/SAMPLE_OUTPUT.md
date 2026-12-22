# SAMPLE_OUTPUT — US Sanctions & OFAC SDN Screening API

- Generated: 2026-12-22T23:57:30+00:00
- API version: **1.0.0** · service: `ofac-screening-api`
- pytest result (mock + live): `53 passed in 34.76s`
- Live OFAC SDN list: **19,635** entries · **20,245** aliases · **72** programs · **1,079** digital currency addresses · list Last-Modified **Fri, 18 Dec 2026 16:32:31 GMT** (published 2026-12-18)

All responses below were produced live: FastAPI `TestClient` → real U.S. Treasury OFAC SDN downloads (`www.treasury.gov/ofac/downloads/sdn.csv` → OFAC publication service, `alt.csv`, `sdn_comments.csv`; no API keys, declarative User-Agent). OFAC updates the SDN list on its own schedule, so entry counts, scores and hit lists may differ when you re-run. Every response is wrapped in the common envelope (`api_version`, `service`, `endpoint`, `request_id`, `generated_at`). The identical `screening_model` block is returned by every screening endpoint and omitted from the JSON below for brevity — see `GET /` for the same model.

## 1. GET /health

```json
{
  "status": "ok",
  "service": "ofac-screening-api",
  "version": "1.0.0",
  "sources": [
    "ofac_sdn_csv",
    "ofac_sdn_aliases_csv",
    "ofac_sdn_comments_csv"
  ]
}
```

## 2. POST /v1/screen — individual ("Vladimir Putin")

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "Vladimir Putin"}'
```

Result: `screening_decision` **BLOCK_AND_ESCALATE** · `top_match_score` **100** · `match_count` **1**

| ent_num | SDN name | Type | Score | Method | Matched name (alias type) | Programs |
| --- | --- | --- | --- | --- | --- | --- |
| 35096 | PUTIN, Vladimir Vladimirovich | individual | 100 | exact_token_set | PUTIN, Vladimir (aka) | RUSSIA-EO14024 |

Decision rationale:

- Top match 'PUTIN, Vladimir Vladimirovich' (ent_num 35096) scored 100/100 via exact_token_set on alias 'PUTIN, Vladimir'; programs: RUSSIA-EO14024.
- Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR.

Response (full JSON):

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
    "query_tokens": [
      "VLADIMIR",
      "PUTIN"
    ],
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
      "programs": [
        "RUSSIA-EO14024"
      ],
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
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 1,
      "aliases_sample": [
        "PUTIN, Vladimir"
      ],
      "remarks": "DOB 07 Oct 1952; POB Leningrad, Russia; nationality Russia; citizen Russia; Gender Male; Secondary sanctions risk: See Section 11 of Executive Order 14024.; President of the Russian Federation.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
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
    "program_filter": null,
    "entity_type_filter": null,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 3
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 3. POST /v1/screen — company name with legal suffix ("Sberbank of Russia PJSC")

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "Sberbank of Russia PJSC", "limit": 3}'
```

Result: `screening_decision` **BLOCK_AND_ESCALATE** · `top_match_score` **100** · `match_count` **2**

| ent_num | SDN name | Type | Score | Method | Matched name (alias type) | Programs |
| --- | --- | --- | --- | --- | --- | --- |
| 17018 | PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA | entity | 100 | exact_token_set | SBERBANK OF RUSSIA (aka) | UKRAINE-EO13662, RUSSIA-EO14024 |
| 18715 | JOINT STOCK COMPANY SBERBANK | entity | 100 | exact_token_set | JSC SBERBANK OF RUSSIA (aka) | UKRAINE-EO13662, RUSSIA-EO14024 |

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "478b192c6dee",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "name": "Sberbank of Russia PJSC",
    "normalized_name": "SBERBANK OF RUSSIA PJSC",
    "query_tokens": [
      "SBERBANK",
      "RUSSIA"
    ],
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 3,
    "include_aliases": true
  },
  "screening_decision": "BLOCK_AND_ESCALATE",
  "decision_guidance": "Strong potential match to the OFAC SDN list. Do not proceed with the transaction; escalate to a compliance officer, verify the match (DOB, nationality, address, identifiers) against the official OFAC record, and hold until cleared.",
  "decision_rationale": [
    "Top match 'PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA' (ent_num 17018) scored 100/100 via exact_token_set on alias 'SBERBANK OF RUSSIA'; programs: UKRAINE-EO13662, RUSSIA-EO14024.",
    "2 OFAC SDN entr(y/ies) scored at or above 60; returning top 2.",
    "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
  ],
  "top_match_score": 100,
  "match_count": 2,
  "matches_returned": 2,
  "matches_truncated": false,
  "matches": [
    {
      "ent_num": "17018",
      "sdn_name": "PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA",
      "sdn_type": "entity",
      "programs": [
        "UKRAINE-EO13662",
        "RUSSIA-EO14024"
      ],
      "title": null,
      "match_score": 100,
      "match_type": "exact_token_set",
      "matched_name": "SBERBANK OF RUSSIA",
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
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 10,
      "aliases_sample": [
        "SBERBANK ROSSII",
        "SBERBANK ROSSII OAO",
        "OTKRYTOE AKTSIONERNOE OBSHCHESTVO SBERBANK ROSSII",
        "SBERBANK OF RUSSIA",
        "PJSC SBERBANK",
        "OPEN JOINT STOCK COMPANY SBERBANK OF RUSSIA",
        "OJSC SBERBANK OF RUSSIA",
        "JOINT STOCK COMMERCIAL SAVINGS BANK OF THE RUSSIAN FEDERATION",
        "JOINT STOCK COMMERCIAL SAVINGS BANK OF THE RUSSIAN SOVIET FEDERATIVE SOCIALIST REPUBLIC",
        "SBERBANK OF RSFSR"
      ],
      "remarks": "SWIFT/BIC SABRRUMM; Website www.sberbank.ru; alt. Website www.sberbank.com; Executive Order 13662 Directive Determination - Subject to Directive 1; Secondary sanctions risk: Ukraine-/Russia-Related Sanctions Regulations, 31 CFR 589.201 and/or 589.209; alt. Secondary sanctions risk: See Section 11 of Executive Order 14024.; Target Type Financial Institution; Executive Order 14024 Directive Information - For more information on directives, please visit the following link: https://home.treasury.gov/policy-issues/financial-sanctions/sanctions-programs-and-country-information/russian-harmful-foreign-activities-sanctions#directives; Executive Order 14024 Directive Information Subject to Directive 3 - All transactions in, provision of financing for, and other dealings in new debt of longer than 14 days maturity or new equity where such new debt or new equity is issued on or after the 'Effective Date (EO 14024 Directive)' associated with this name are prohibited.; Listing Date (EO 14024 Direct ive 2): 24 Feb 2022; Effective Date (EO 14024 Directive 2): 26 Mar 2022; Listing Date (EO 14024 Directive 3): 24 Feb 2022; Effective Date (EO 14024 Directive 3): 26 Mar 2022; Tax ID No. 7707083893 (Russia); Registration Number 1027700132195 (Russia); For more information on directives, please visit the following link: http://www.treasury.gov/resource-center/sanctions/Programs/Pages/ukraine.aspx#directives.; a.k.a. 'SBERBANK INDIA'; a.k.a. 'SBERBANK MUMBAI'.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=17018"
    },
    {
      "ent_num": "18715",
      "sdn_name": "JOINT STOCK COMPANY SBERBANK",
      "sdn_type": "entity",
      "programs": [
        "UKRAINE-EO13662",
        "RUSSIA-EO14024"
      ],
      "title": null,
      "match_score": 100,
      "match_type": "exact_token_set",
      "matched_name": "JSC SBERBANK OF RUSSIA",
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
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 7,
      "aliases_sample": [
        "SUBSIDIARY BANK SBERBANK OF RUSSIA PUBLIC JOINT STOCK COMPANY",
        "SBERBANK OF RUSSIA SUBSIDIARY BANK PUBLIC JOINT STOCK COMPANY",
        "PUBLICHNE AKTSIONERNE TOVARYSTVO DOCHIRNII BANK SBERBANKU ROSII",
        "JSC SBERBANK OF RUSSIA",
        "SBERBANK OF RUSSIA SUBSIDIARY BANK PRIVATE JOINT STOCK COMPANY",
        "JSC SBERBANK",
        "AKTSIONERNE TOVARYSTVO SBERBANK"
      ],
      "remarks": "SWIFT/BIC SABRUAUK; Website www.sberbank.ua; alt. Website sbrf.com.ua; Executive Order 13662 Directive Determination - Subject to Directive 1; Secondary sanctions risk: Ukraine-/Russia-Related Sanctions Regulations, 31 CFR 589.201 and/or 589.209; alt. Secondary sanctions risk: See Section 11 of Executive Order 14024.; Executive Order 14024 Directive Information - For more information on directives, please visit the following link: https://home.treasury.gov/policy-issues/financial-sanctions/sanctions-programs-and-country-information/russian-harmful-foreign-activities-sanctions#directives; Listing Date (EO 14024 Directive 2): 24 Feb 2022; Effective Date (EO 14024 Directive 2): 26 Mar 2022; Registration ID 25959784 (Ukraine); Tax ID No. 259597826652 (Ukraine); For more information on directives, please visit the following link: http://www.treasury.gov/resource-center/sanctions/Programs/Pages/ukraine.aspx#directives; Linked To: PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=18715"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.0,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3600.0
  },
  "evidence": {
    "candidates_scored": 153,
    "candidates_truncated": false,
    "identifier_hits": 0,
    "program_filter": null,
    "entity_type_filter": null,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 4. POST /v1/screen — alias match ("SBERBANK OF RUSSIA")

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "SBERBANK OF RUSSIA"}'
```

Result: `screening_decision` **BLOCK_AND_ESCALATE** · `match_score` **100** · `matched_alias` **True** (`aka`) · `matched_name` **SBERBANK OF RUSSIA** · `sdn_name` **PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA**

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "edc97da994fb",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "name": "SBERBANK OF RUSSIA",
    "normalized_name": "SBERBANK OF RUSSIA",
    "query_tokens": [
      "SBERBANK",
      "RUSSIA"
    ],
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 5,
    "include_aliases": true
  },
  "screening_decision": "BLOCK_AND_ESCALATE",
  "decision_guidance": "Strong potential match to the OFAC SDN list. Do not proceed with the transaction; escalate to a compliance officer, verify the match (DOB, nationality, address, identifiers) against the official OFAC record, and hold until cleared.",
  "decision_rationale": [
    "Top match 'PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA' (ent_num 17018) scored 100/100 via exact_normalized on alias 'SBERBANK OF RUSSIA'; programs: UKRAINE-EO13662, RUSSIA-EO14024.",
    "2 OFAC SDN entr(y/ies) scored at or above 60; returning top 2.",
    "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
  ],
  "top_match_score": 100,
  "match_count": 2,
  "matches_returned": 2,
  "matches_truncated": false,
  "matches": [
    {
      "ent_num": "17018",
      "sdn_name": "PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA",
      "sdn_type": "entity",
      "programs": [
        "UKRAINE-EO13662",
        "RUSSIA-EO14024"
      ],
      "title": null,
      "match_score": 100,
      "match_type": "exact_normalized",
      "matched_name": "SBERBANK OF RUSSIA",
      "matched_alias": true,
      "alias_type": "aka",
      "score_breakdown": {
        "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
        "token_dice": 0.0,
        "query_coverage": 0.0,
        "matched_tokens": [],
        "method": "exact_normalized",
        "score_before_floor": 100.0
      },
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 10,
      "aliases_sample": [
        "SBERBANK ROSSII",
        "SBERBANK ROSSII OAO",
        "OTKRYTOE AKTSIONERNOE OBSHCHESTVO SBERBANK ROSSII",
        "SBERBANK OF RUSSIA",
        "PJSC SBERBANK",
        "OPEN JOINT STOCK COMPANY SBERBANK OF RUSSIA",
        "OJSC SBERBANK OF RUSSIA",
        "JOINT STOCK COMMERCIAL SAVINGS BANK OF THE RUSSIAN FEDERATION",
        "JOINT STOCK COMMERCIAL SAVINGS BANK OF THE RUSSIAN SOVIET FEDERATIVE SOCIALIST REPUBLIC",
        "SBERBANK OF RSFSR"
      ],
      "remarks": "SWIFT/BIC SABRRUMM; Website www.sberbank.ru; alt. Website www.sberbank.com; Executive Order 13662 Directive Determination - Subject to Directive 1; Secondary sanctions risk: Ukraine-/Russia-Related Sanctions Regulations, 31 CFR 589.201 and/or 589.209; alt. Secondary sanctions risk: See Section 11 of Executive Order 14024.; Target Type Financial Institution; Executive Order 14024 Directive Information - For more information on directives, please visit the following link: https://home.treasury.gov/policy-issues/financial-sanctions/sanctions-programs-and-country-information/russian-harmful-foreign-activities-sanctions#directives; Executive Order 14024 Directive Information Subject to Directive 3 - All transactions in, provision of financing for, and other dealings in new debt of longer than 14 days maturity or new equity where such new debt or new equity is issued on or after the 'Effective Date (EO 14024 Directive)' associated with this name are prohibited.; Listing Date (EO 14024 Direct ive 2): 24 Feb 2022; Effective Date (EO 14024 Directive 2): 26 Mar 2022; Listing Date (EO 14024 Directive 3): 24 Feb 2022; Effective Date (EO 14024 Directive 3): 26 Mar 2022; Tax ID No. 7707083893 (Russia); Registration Number 1027700132195 (Russia); For more information on directives, please visit the following link: http://www.treasury.gov/resource-center/sanctions/Programs/Pages/ukraine.aspx#directives.; a.k.a. 'SBERBANK INDIA'; a.k.a. 'SBERBANK MUMBAI'.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=17018"
    },
    {
      "ent_num": "18715",
      "sdn_name": "JOINT STOCK COMPANY SBERBANK",
      "sdn_type": "entity",
      "programs": [
        "UKRAINE-EO13662",
        "RUSSIA-EO14024"
      ],
      "title": null,
      "match_score": 100,
      "match_type": "exact_token_set",
      "matched_name": "JSC SBERBANK OF RUSSIA",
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
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 7,
      "aliases_sample": [
        "SUBSIDIARY BANK SBERBANK OF RUSSIA PUBLIC JOINT STOCK COMPANY",
        "SBERBANK OF RUSSIA SUBSIDIARY BANK PUBLIC JOINT STOCK COMPANY",
        "PUBLICHNE AKTSIONERNE TOVARYSTVO DOCHIRNII BANK SBERBANKU ROSII",
        "JSC SBERBANK OF RUSSIA",
        "SBERBANK OF RUSSIA SUBSIDIARY BANK PRIVATE JOINT STOCK COMPANY",
        "JSC SBERBANK",
        "AKTSIONERNE TOVARYSTVO SBERBANK"
      ],
      "remarks": "SWIFT/BIC SABRUAUK; Website www.sberbank.ua; alt. Website sbrf.com.ua; Executive Order 13662 Directive Determination - Subject to Directive 1; Secondary sanctions risk: Ukraine-/Russia-Related Sanctions Regulations, 31 CFR 589.201 and/or 589.209; alt. Secondary sanctions risk: See Section 11 of Executive Order 14024.; Executive Order 14024 Directive Information - For more information on directives, please visit the following link: https://home.treasury.gov/policy-issues/financial-sanctions/sanctions-programs-and-country-information/russian-harmful-foreign-activities-sanctions#directives; Listing Date (EO 14024 Directive 2): 24 Feb 2022; Effective Date (EO 14024 Directive 2): 26 Mar 2022; Registration ID 25959784 (Ukraine); Tax ID No. 259597826652 (Ukraine); For more information on directives, please visit the following link: http://www.treasury.gov/resource-center/sanctions/Programs/Pages/ukraine.aspx#directives; Linked To: PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=18715"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.1,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3599.9
  },
  "evidence": {
    "candidates_scored": 153,
    "candidates_truncated": false,
    "identifier_hits": 0,
    "program_filter": null,
    "entity_type_filter": null,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 5. POST /v1/screen — program filter ("Sberbank", `program: RUSSIA-EO14024`)

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "Sberbank", "limit": 3, "program": "RUSSIA-EO14024"}'
```

Result: `screening_decision` **BLOCK_AND_ESCALATE** · `top_match_score` **100** · `match_count` **19**

| ent_num | SDN name | Type | Score | Method | Matched name (alias type) | Programs |
| --- | --- | --- | --- | --- | --- | --- |
| 17018 | PUBLIC JOINT STOCK COMPANY SBERBANK OF RUSSIA | entity | 100 | exact_token_set | PJSC SBERBANK (aka) | UKRAINE-EO13662, RUSSIA-EO14024 |
| 18715 | JOINT STOCK COMPANY SBERBANK | entity | 100 | exact_token_set | JSC SBERBANK (aka) | UKRAINE-EO13662, RUSSIA-EO14024 |
| 18669 | LIMITED LIABILITY COMPANY SBERBANK CAPITAL | entity | 94 | exact_token_subset | LIMITED LIABILITY COMPANY SBERBANK CAPITAL | UKRAINE-EO13662, RUSSIA-EO14024 |

## 6. POST /v1/screen — typo ("Vladmir Vladimirovich")

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "Vladmir Vladimirovich", "limit": 3}'
```

Result: `screening_decision` **MANUAL_REVIEW** · `top_match_score` **84** · `match_count` **21**

| ent_num | SDN name | Type | Score | Method | Matched name (alias type) | Programs |
| --- | --- | --- | --- | --- | --- | --- |
| 28350 | NEMTSEV, Vladimir Vladimirovich | individual | 84 | fuzzy_token_weighted | NEMTSEV, Vladimir Vladimirovich | UKRAINE-EO13660 |
| 33193 | VASHKEVICH, Vladimir Vladimirovich | individual | 84 | fuzzy_token_weighted | VASHKEVICH, Vladimir Vladimirovich | BELARUS-EO14038 |
| 35096 | PUTIN, Vladimir Vladimirovich | individual | 84 | fuzzy_token_weighted | PUTIN, Vladimir Vladimirovich | RUSSIA-EO14024 |

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "95373dfd6c4f",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "name": "Vladmir Vladimirovich",
    "normalized_name": "VLADMIR VLADIMIROVICH",
    "query_tokens": [
      "VLADMIR",
      "VLADIMIROVICH"
    ],
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 3,
    "include_aliases": true
  },
  "screening_decision": "MANUAL_REVIEW",
  "decision_guidance": "Possible fuzzy match to the OFAC SDN list. Route to manual compliance review; compare identifiers and confirm whether it is a true match or a false positive before proceeding.",
  "decision_rationale": [
    "Top match 'NEMTSEV, Vladimir Vladimirovich' (ent_num 28350) scored 84/100 via fuzzy_token_weighted; programs: UKRAINE-EO13660.",
    "21 OFAC SDN entr(y/ies) scored at or above 60; returning top 3.",
    "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
  ],
  "top_match_score": 84,
  "match_count": 21,
  "matches_returned": 3,
  "matches_truncated": true,
  "matches": [
    {
      "ent_num": "28350",
      "sdn_name": "NEMTSEV, Vladimir Vladimirovich",
      "sdn_type": "individual",
      "programs": [
        "UKRAINE-EO13660"
      ],
      "title": null,
      "match_score": 84,
      "match_type": "fuzzy_token_weighted",
      "matched_name": "NEMTSEV, Vladimir Vladimirovich",
      "matched_alias": false,
      "alias_type": null,
      "score_breakdown": {
        "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
        "method": "fuzzy_token_weighted",
        "token_dice": 0.75,
        "query_coverage": 0.9375,
        "matched_tokens": [
          {
            "query_token": "VLADIMIROVICH",
            "list_token": "VLADIMIROVICH",
            "similarity": 1.0
          },
          {
            "query_token": "VLADMIR",
            "list_token": "VLADIMIR",
            "similarity": 0.875
          }
        ],
        "score_before_floor": 84.38
      },
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 1,
      "aliases_sample": [
        "NEMTSEV, Volodymyr Volodymyrovych"
      ],
      "remarks": "DOB 15 Nov 1971; POB Sevastopol, Ukraine; Gender Male; Secondary sanctions risk: Ukraine-/Russia-Related Sanctions Regulations, 31 CFR 589.201 and/or 589.209.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=28350"
    },
    {
      "ent_num": "33193",
      "sdn_name": "VASHKEVICH, Vladimir Vladimirovich",
      "sdn_type": "individual",
      "programs": [
        "BELARUS-EO14038"
      ],
      "title": null,
      "match_score": 84,
      "match_type": "fuzzy_token_weighted",
      "matched_name": "VASHKEVICH, Vladimir Vladimirovich",
      "matched_alias": false,
      "alias_type": null,
      "score_breakdown": {
        "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
        "method": "fuzzy_token_weighted",
        "token_dice": 0.75,
        "query_coverage": 0.9375,
        "matched_tokens": [
          {
            "query_token": "VLADIMIROVICH",
            "list_token": "VLADIMIROVICH",
            "similarity": 1.0
          },
          {
            "query_token": "VLADMIR",
            "list_token": "VLADIMIR",
            "similarity": 0.875
          }
        ],
        "score_before_floor": 84.38
      },
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 1,
      "aliases_sample": [
        "VASHKEVICH, Vladimir"
      ],
      "remarks": "DOB 29 Nov 1977; nationality Belarus; Gender Male; National ID No. 3291177B038PB2 (Belarus); Tax ID No. AB3145969 (Belarus).",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=33193"
    },
    {
      "ent_num": "35096",
      "sdn_name": "PUTIN, Vladimir Vladimirovich",
      "sdn_type": "individual",
      "programs": [
        "RUSSIA-EO14024"
      ],
      "title": "President of the Russian Federation",
      "match_score": 84,
      "match_type": "fuzzy_token_weighted",
      "matched_name": "PUTIN, Vladimir Vladimirovich",
      "matched_alias": false,
      "alias_type": null,
      "score_breakdown": {
        "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
        "method": "fuzzy_token_weighted",
        "token_dice": 0.75,
        "query_coverage": 0.9375,
        "matched_tokens": [
          {
            "query_token": "VLADIMIROVICH",
            "list_token": "VLADIMIROVICH",
            "similarity": 1.0
          },
          {
            "query_token": "VLADMIR",
            "list_token": "VLADIMIR",
            "similarity": 0.875
          }
        ],
        "score_before_floor": 84.38
      },
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [],
      "alias_count": 1,
      "aliases_sample": [
        "PUTIN, Vladimir"
      ],
      "remarks": "DOB 07 Oct 1952; POB Leningrad, Russia; nationality Russia; citizen Russia; Gender Male; Secondary sanctions risk: See Section 11 of Executive Order 14024.; President of the Russian Federation.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.1,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3599.9
  },
  "evidence": {
    "candidates_scored": 306,
    "candidates_truncated": false,
    "identifier_hits": 0,
    "program_filter": null,
    "entity_type_filter": null,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 7. POST /v1/screen — digital currency (crypto wallet) address

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"}'
```

Result: `screening_decision` **BLOCK_AND_ESCALATE** · `match_type` **digital_currency_address** · `match_score` **100** · `sdn_name` **BANK MARKAZI JOMHOURI ISLAMI IRAN** (ent_num 4632, programs IRAN, SDGT, IRGC, IFSR)

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "fe419cdce0ed",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81",
    "normalized_name": "TNIQ9AXBP9EJUQHDHRWRFVAA8U3GUQZH81",
    "query_tokens": [
      "TNIQ9AXBP9EJUQHDHRWRFVAA8U3GUQZH81"
    ],
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 5,
    "include_aliases": true
  },
  "screening_decision": "BLOCK_AND_ESCALATE",
  "decision_guidance": "Strong potential match to the OFAC SDN list. Do not proceed with the transaction; escalate to a compliance officer, verify the match (DOB, nationality, address, identifiers) against the official OFAC record, and hold until cleared.",
  "decision_rationale": [
    "Top match 'BANK MARKAZI JOMHOURI ISLAMI IRAN' (ent_num 4632) scored 100/100 via digital_currency_address; programs: IRAN, SDGT, IRGC, IFSR.",
    "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
  ],
  "top_match_score": 100,
  "match_count": 1,
  "matches_returned": 1,
  "matches_truncated": false,
  "matches": [
    {
      "ent_num": "4632",
      "sdn_name": "BANK MARKAZI JOMHOURI ISLAMI IRAN",
      "sdn_type": "entity",
      "programs": [
        "IRAN",
        "SDGT",
        "IRGC",
        "IFSR"
      ],
      "title": null,
      "match_score": 100,
      "match_type": "digital_currency_address",
      "matched_name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81",
      "matched_alias": false,
      "alias_type": null,
      "score_breakdown": {
        "method": "digital_currency_address_exact",
        "matched_identifier": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"
      },
      "call_sign": null,
      "vessel_type": null,
      "vessel_flag": null,
      "vessel_owner": null,
      "imo_number": null,
      "digital_currency_addresses": [
        {
          "currency": "TRX",
          "address": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"
        },
        {
          "currency": "TRX",
          "address": "TTiDLWE6fZK8okMJv6ijg42yrH6W2pjSr9"
        },
        {
          "currency": "TRX",
          "address": "TAhwhFv3JpK39Nc2m8W5LPCcoTisutiRfp"
        },
        {
          "currency": "TRX",
          "address": "TJdgB1k6ot3f2nLuZug6D8eD3HavTmzmSK"
        },
        {
          "currency": "TRX",
          "address": "TXGHxdYbGy574z5hBu4LNzq9NzjZQ9bhUf"
        },
        {
          "currency": "TRX",
          "address": "TFQbqaNbmq2xsVor2NbufLkYZvxFC9wC7k"
        }
      ],
      "alias_count": 3,
      "aliases_sample": [
        "CENTRAL BANK OF THE ISLAMIC REPUBLIC OF IRAN",
        "BANK MARKAZI IRAN",
        "CENTRAL BANK OF IRAN"
      ],
      "remarks": "Additional Sanctions Information - Subject to Secondary Sanctions; Secondary sanctions risk: section 1(b) of Executive Order 13224, as amended by Executive Order 13886; Digital Currency Address - TRX TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81; alt. Digital Currency Address - TRX TTiDLWE6fZK8okMJv6ijg42yrH6W2pjSr9; alt. Digital Currency Address - TRX TAhwhFv3JpK39Nc2m8W5LPCcoTisutiRfp; alt. Digital Currency Address - TRX TJdgB1k6ot3f2nLuZug6D8eD3HavTmzmSK; alt. Digital Currency Address - TRX TXGHxdYbGy574z5hBu4LNzq9NzjZQ9bhUf; alt. Digital Currency Address - TRX TFQbqaNbmq2xsVor2NbufLkYZvxFC9wC7k; Linked To: ISLAMIC REVOLUTIONARY GUARD CORPS (IRGC)-QODS FORCE; Linked To: HIZBALLAH.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=4632"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.3,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3599.7
  },
  "evidence": {
    "candidates_scored": 0,
    "candidates_truncated": false,
    "identifier_hits": 1,
    "program_filter": null,
    "entity_type_filter": null,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 8. POST /v1/screen — vessel IMO number ("7406784")

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "7406784"}'
```

Result: `screening_decision` **BLOCK_AND_ESCALATE** · `match_type` **imo_number** · `sdn_name` **EBANO** · `vessel_type` **General Cargo** · `vessel_flag` **Panama** · `imo_number` **7406784**

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "310152be2208",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "name": "7406784",
    "normalized_name": "7406784",
    "query_tokens": [
      "7406784"
    ],
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 5,
    "include_aliases": true
  },
  "screening_decision": "BLOCK_AND_ESCALATE",
  "decision_guidance": "Strong potential match to the OFAC SDN list. Do not proceed with the transaction; escalate to a compliance officer, verify the match (DOB, nationality, address, identifiers) against the official OFAC record, and hold until cleared.",
  "decision_rationale": [
    "Top match 'EBANO' (ent_num 4243) scored 100/100 via imo_number; programs: CUBA.",
    "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
  ],
  "top_match_score": 100,
  "match_count": 1,
  "matches_returned": 1,
  "matches_truncated": false,
  "matches": [
    {
      "ent_num": "4243",
      "sdn_name": "EBANO",
      "sdn_type": "vessel",
      "programs": [
        "CUBA"
      ],
      "title": null,
      "match_score": 100,
      "match_type": "imo_number",
      "matched_name": "7406784",
      "matched_alias": false,
      "alias_type": null,
      "score_breakdown": {
        "method": "imo_number_exact",
        "matched_identifier": "7406784"
      },
      "call_sign": null,
      "vessel_type": "General Cargo",
      "vessel_flag": "Panama",
      "vessel_owner": null,
      "imo_number": "7406784",
      "digital_currency_addresses": [],
      "alias_count": 0,
      "aliases_sample": [],
      "remarks": "Vessel Registration Identification IMO 7406784; f.k.a. 'ANA I'; f.k.a. 'SAND SWAN'.",
      "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=4243"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.3,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3599.7
  },
  "evidence": {
    "candidates_scored": 0,
    "candidates_truncated": false,
    "identifier_hits": 1,
    "program_filter": null,
    "entity_type_filter": null,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 9. POST /v1/screen — CLEAR ("Totally Unrelated Company XYZ 98765")

```bash
curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \
  -d '{"name": "Totally Unrelated Company XYZ 98765"}'
```

Result: `screening_decision` **CLEAR** · `top_match_score` **0** · `matches` **0**

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "screen",
  "request_id": "1b767d298983",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "name": "Totally Unrelated Company XYZ 98765",
    "normalized_name": "TOTALLY UNRELATED COMPANY XYZ 98765",
    "query_tokens": [
      "TOTALLY",
      "UNRELATED",
      "XYZ",
      "98765"
    ],
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 5,
    "include_aliases": true
  },
  "screening_decision": "CLEAR",
  "decision_guidance": "No OFAC SDN match at or above the review threshold. This is not a guarantee of absence of sanctions risk — rescreen after list updates and check other lists (BIS Entity List, UK OFSI, EU) where required.",
  "decision_rationale": [
    "No OFAC SDN entry reached the `min_score` floor (60) for this query."
  ],
  "top_match_score": 0,
  "match_count": 0,
  "matches_returned": 0,
  "matches_truncated": false,
  "matches": [],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.3,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3599.7
  },
  "evidence": {
    "candidates_scored": 5,
    "candidates_truncated": false,
    "identifier_hits": 0,
    "program_filter": null,
    "entity_type_filter": null,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 10. POST /v1/batch-screen — 3 names

```bash
curl -X POST "$BASE_URL/v1/batch-screen" -H "Content-Type: application/json" \
  -d '{"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"]}'
```

Result: `total_screened` **3** · `block_and_escalate` **2** · `manual_review` **0** · `clear` **1** · `max_match_score` **100**

| # | Name | Decision | Top score | Match count | Top SDN name |
| --- | --- | --- | --- | --- | --- |
| 1 | Vladimir Putin | BLOCK_AND_ESCALATE | 100 | 1 | PUTIN, Vladimir Vladimirovich |
| 2 | Gazprombank | BLOCK_AND_ESCALATE | 94 | 3 | GAZPROMBANK JOINT STOCK COMPANY |
| 3 | Acme Trading LLC | CLEAR | 0 | 0 | — |

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "batch_screen",
  "request_id": "f1d8400f7bf4",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "count": 3,
    "entity_type": null,
    "program": null,
    "min_score": 60,
    "limit": 3,
    "include_aliases": true
  },
  "summary": {
    "total_screened": 3,
    "block_and_escalate": 2,
    "manual_review": 0,
    "clear": 1,
    "with_matches": 2,
    "max_match_score": 100,
    "matches_total": 4,
    "screened_at": "2026-12-22T23:57:30Z"
  },
  "results": [
    {
      "name": "Vladimir Putin",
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
          "programs": [
            "RUSSIA-EO14024"
          ],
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
          "call_sign": null,
          "vessel_type": null,
          "vessel_flag": null,
          "vessel_owner": null,
          "imo_number": null,
          "digital_currency_addresses": [],
          "alias_count": 1,
          "aliases_sample": [
            "PUTIN, Vladimir"
          ],
          "remarks": "DOB 07 Oct 1952; POB Leningrad, Russia; nationality Russia; citizen Russia; Gender Male; Secondary sanctions risk: See Section 11 of Executive Order 14024.; President of the Russian Federation.",
          "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
        }
      ]
    },
    {
      "name": "Gazprombank",
      "screening_decision": "BLOCK_AND_ESCALATE",
      "decision_guidance": "Strong potential match to the OFAC SDN list. Do not proceed with the transaction; escalate to a compliance officer, verify the match (DOB, nationality, address, identifiers) against the official OFAC record, and hold until cleared.",
      "decision_rationale": [
        "Top match 'GAZPROMBANK JOINT STOCK COMPANY' (ent_num 17016) scored 94/100 via exact_token_subset; programs: UKRAINE-EO13662, RUSSIA-EO14024.",
        "3 OFAC SDN entr(y/ies) scored at or above 60; returning top 3.",
        "Decision rule: >= 85 → BLOCK_AND_ESCALATE; 65-84 → MANUAL_REVIEW; below 65 → CLEAR."
      ],
      "top_match_score": 94,
      "match_count": 3,
      "matches_returned": 3,
      "matches_truncated": false,
      "matches": [
        {
          "ent_num": "17016",
          "sdn_name": "GAZPROMBANK JOINT STOCK COMPANY",
          "sdn_type": "entity",
          "programs": [
            "UKRAINE-EO13662",
            "RUSSIA-EO14024"
          ],
          "title": null,
          "match_score": 94,
          "match_type": "exact_token_subset",
          "matched_name": "GAZPROMBANK JOINT STOCK COMPANY",
          "matched_alias": false,
          "alias_type": null,
          "score_breakdown": {
            "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
            "method": "exact_token_subset",
            "token_dice": 0.5,
            "query_coverage": 1.0,
            "matched_tokens": [
              {
                "query_token": "GAZPROMBANK",
                "list_token": "GAZPROMBANK",
                "similarity": 1.0
              }
            ],
            "score_before_floor": 94.0
          },
          "call_sign": null,
          "vessel_type": null,
          "vessel_flag": null,
          "vessel_owner": null,
          "imo_number": null,
          "digital_currency_addresses": [],
          "alias_count": 3,
          "aliases_sample": [
            "GAZPROMBANK OPEN JOINT STOCK COMPANY",
            "BANK GPB JSC",
            "JOINT STOCK BANK OF THE GAS INDUSTRY GAZPROMBANK"
          ],
          "remarks": "SWIFT/BIC GAZPRUMM; Website www.gazprombank.ru; Executive Order 13662 Directive Determination - Subject to Directive 1; Secondary sanctions risk: Ukraine-/Russia-Related Sanctions Regulations, 31 CFR 589.201 and/or 589.209; alt. Secondary sanctions risk: See Section 11 of Executive Order 14024.; Organization Established Date 31 Jul 1990; alt. Organization Established Date 31 Jul 1990; Target Type Financial Institution; alt. Target Type State-Owned Enterprise; Executive Order 14024 Directive Information - For more information on directives, please visit the following link: https://home.treasury.gov/policy-issues/financial-sanctions/sanctions-programs-and-country-information/russian-harmful-foreign-activities-sanctions#directives; Executive Order 14024 Directive Information Subject to Directive 3 - All transactions in, provision of financing for, and other dealings in new debt of longer than 14 days maturity or new equity where such new debt or new equity is issued on or after the 'Effec tive Date (EO 14024 Directive)' associated with this name are prohibited.; Listing Date (EO 14024 Directive 3): 24 Feb 2022; Effective Date (EO 14024 Directive 3): 26 Mar 2022; Tax ID No. 7744001497 (Russia); Legal Entity Number 253400WSS48YWMBUA688; Registration Number 1027700167110 (Russia); For more information on directives, please visit the following link: https://ofac.treasury.gov/sanctions-programs-and-country-information/ukraine-russia-related-sanctions#directives.",
          "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=17016"
        },
        {
          "ent_num": "20312",
          "sdn_name": "GAZPROMBANK (SWITZERLAND) LTD",
          "sdn_type": "entity",
          "programs": [
            "UKRAINE-EO13662",
            "RUSSIA-EO14024"
          ],
          "title": null,
          "match_score": 94,
          "match_type": "exact_token_subset",
          "matched_name": "GAZPROMBANK (SWITZERLAND) LTD",
          "matched_alias": false,
          "alias_type": null,
          "score_breakdown": {
            "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
            "method": "exact_token_subset",
            "token_dice": 0.6667,
            "query_coverage": 1.0,
            "matched_tokens": [
              {
                "query_token": "GAZPROMBANK",
                "list_token": "GAZPROMBANK",
                "similarity": 1.0
              }
            ],
            "score_before_floor": 94.0
          },
          "call_sign": null,
          "vessel_type": null,
          "vessel_flag": null,
          "vessel_owner": null,
          "imo_number": null,
          "digital_currency_addresses": [],
          "alias_count": 2,
          "aliases_sample": [
            "GAZPROMBANK SCHWEIZ AG",
            "RUSSISCHE KOMMERZIAL BANK AG"
          ],
          "remarks": "SWIFT/BIC RKBZCHZZ; Website www.gazprombank.ch; Executive Order 13662 Directive Determination - Subject to Directive 1; Secondary sanctions risk: Ukraine-/Russia-Related Sanctions Regulations, 31 CFR 589.201 and/or 589.209; alt. Secondary sanctions risk: See Section 11 of Executive Order 14024.; Target Type Financial Institution; alt. Target Type State-Owned Enterprise; Legal Entity Number 529900I9DRT12XN43G84; For more information on directives, please visit the following link: https://ofac.treasury.gov/sanctions-programs-and-country-information/ukraine-russia-related-sanctions#directives; Linked To: GAZPROMBANK JOINT STOCK COMPANY.",
          "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=20312"
        },
        {
          "ent_num": "49257",
          "sdn_name": "OOO GAZPROMMASH",
          "sdn_type": "entity",
          "programs": [
            "RUSSIA-EO14024"
          ],
          "title": null,
          "match_score": 73,
          "match_type": "fuzzy_token_weighted",
          "matched_name": "OOO GAZPROMMASH",
          "matched_alias": false,
          "alias_type": null,
          "score_breakdown": {
            "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
            "method": "fuzzy_token_weighted",
            "token_dice": 0.7273,
            "query_coverage": 0.7273,
            "matched_tokens": [
              {
                "query_token": "GAZPROMBANK",
                "list_token": "GAZPROMMASH",
                "similarity": 0.7273
              }
            ],
            "score_before_floor": 72.73
          },
          "call_sign": null,
          "vessel_type": null,
          "vessel_flag": null,
          "vessel_owner": null,
          "imo_number": null,
          "digital_currency_addresses": [],
          "alias_count": 0,
          "aliases_sample": [],
          "remarks": "Secondary sanctions risk: See Section 11 of Executive Order 14024.; Tax ID No. 6450027395 (Russia); Registration Number 1026402197502 (Russia).",
          "official_profile_url": "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=49257"
        }
      ]
    },
    {
      "name": "Acme Trading LLC",
      "screening_decision": "CLEAR",
      "decision_guidance": "No OFAC SDN match at or above the review threshold. This is not a guarantee of absence of sanctions risk — rescreen after list updates and check other lists (BIS Entity List, UK OFSI, EU) where required.",
      "decision_rationale": [
        "No OFAC SDN entry reached the `min_score` floor (60) for this query."
      ],
      "top_match_score": 0,
      "match_count": 0,
      "matches_returned": 0,
      "matches_truncated": false,
      "matches": []
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.3,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3599.7
  },
  "evidence": {
    "candidates_scored": 753,
    "any_candidates_truncated": false,
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
}
```

## 11. GET /v1/programs

```bash
curl "$BASE_URL/v1/programs"
```

Result: `program_count` **72** · `total_entries` **19635** · top 15 programs below (full list in the JSON after them).

| Program | Family | Entries | Label |
| --- | --- | --- | --- |
| RUSSIA-EO14024 | RUSSIA | 6345 | Russia-related sanctions (E.O. 14024) |
| SDGT | SDGT | 3417 | Specially Designated Global Terrorists (E.O. 13224) |
| IFSR | IFSR | 1623 | Iranian Financial Sanctions Regulations (31 CFR 560) |
| SDNTK | SDNTK | 1299 | Foreign narcotics kingpins (21 U.S.C. 1901 et seq.) |
| NPWMD | NPWMD | 1204 | Weapons of mass destruction proliferators (E.O. 13382) |
| IRAN-EO13902 | IRAN | 1134 | Iran-related sanctions (E.O. 13902) |
| ILLICIT-DRUGS-EO14059 | ILLICIT | 864 | Illicit drug trade sanctions (E.O. 14059) |
| GLOMAG | GLOMAG | 739 | Global Magnitsky human rights sanctions (E.O. 13818) |
| IRAN | IRAN | 678 | Iran sanctions (31 CFR 560) |
| UKRAINE-EO13662 | UKRAINE | 536 | Ukraine-/Russia-related sanctions (E.O. 13662) |
| IRAN-EO13846 | IRAN | 526 | Iran-related sanctions (E.O. 13846) |
| TCO | TCO | 475 | Transnational criminal organizations (E.O. 13581) |
| IRGC | IRGC | 289 | Islamic Revolutionary Guard Corps-related sanctions |
| CYBER2 | CYBER2 | 260 | Significant malicious cyber-enabled activity (E.O. 13694 / 13757) |
| IRAN-HR | IRAN | 222 | Iran human rights abuses (E.O. 13553) |

Response (programs list truncated to the top 15 for this document; the live call returns all):

```json
{
  "api_version": "1.0.0",
  "service": "ofac-screening-api",
  "endpoint": "programs",
  "request_id": "0356e4ff638e",
  "generated_at": "2026-12-22T23:57:30Z",
  "query": {
    "q": null
  },
  "program_count": 72,
  "programs_returned": 72,
  "total_entries": 19635,
  "programs": [
    {
      "program": "RUSSIA-EO14024",
      "family": "RUSSIA",
      "entry_count": 6345,
      "label": "Russia-related sanctions (E.O. 14024)"
    },
    {
      "program": "SDGT",
      "family": "SDGT",
      "entry_count": 3417,
      "label": "Specially Designated Global Terrorists (E.O. 13224)"
    },
    {
      "program": "IFSR",
      "family": "IFSR",
      "entry_count": 1623,
      "label": "Iranian Financial Sanctions Regulations (31 CFR 560)"
    },
    {
      "program": "SDNTK",
      "family": "SDNTK",
      "entry_count": 1299,
      "label": "Foreign narcotics kingpins (21 U.S.C. 1901 et seq.)"
    },
    {
      "program": "NPWMD",
      "family": "NPWMD",
      "entry_count": 1204,
      "label": "Weapons of mass destruction proliferators (E.O. 13382)"
    },
    {
      "program": "IRAN-EO13902",
      "family": "IRAN",
      "entry_count": 1134,
      "label": "Iran-related sanctions (E.O. 13902)"
    },
    {
      "program": "ILLICIT-DRUGS-EO14059",
      "family": "ILLICIT",
      "entry_count": 864,
      "label": "Illicit drug trade sanctions (E.O. 14059)"
    },
    {
      "program": "GLOMAG",
      "family": "GLOMAG",
      "entry_count": 739,
      "label": "Global Magnitsky human rights sanctions (E.O. 13818)"
    },
    {
      "program": "IRAN",
      "family": "IRAN",
      "entry_count": 678,
      "label": "Iran sanctions (31 CFR 560)"
    },
    {
      "program": "UKRAINE-EO13662",
      "family": "UKRAINE",
      "entry_count": 536,
      "label": "Ukraine-/Russia-related sanctions (E.O. 13662)"
    },
    {
      "program": "IRAN-EO13846",
      "family": "IRAN",
      "entry_count": 526,
      "label": "Iran-related sanctions (E.O. 13846)"
    },
    {
      "program": "TCO",
      "family": "TCO",
      "entry_count": 475,
      "label": "Transnational criminal organizations (E.O. 13581)"
    },
    {
      "program": "IRGC",
      "family": "IRGC",
      "entry_count": 289,
      "label": "Islamic Revolutionary Guard Corps-related sanctions"
    },
    {
      "program": "CYBER2",
      "family": "CYBER2",
      "entry_count": 260,
      "label": "Significant malicious cyber-enabled activity (E.O. 13694 / 13757)"
    },
    {
      "program": "IRAN-HR",
      "family": "IRAN",
      "entry_count": 222,
      "label": "Iran human rights abuses (E.O. 13553)"
    }
  ],
  "list_meta": {
    "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
    "source_url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "files": [
      {
        "name": "sdn.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn.csv",
        "bytes": 5873521,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:08Z"
      },
      {
        "name": "alt.csv",
        "url": "https://www.treasury.gov/ofac/downloads/alt.csv",
        "bytes": 1066567,
        "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
        "fetched_at": "2026-12-22T23:57:18Z"
      },
      {
        "name": "sdn_comments.csv",
        "url": "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
        "bytes": 48137,
        "last_modified": "Fri, 18 Dec 2026 16:32:32 GMT",
        "fetched_at": "2026-12-22T23:57:29Z"
      }
    ],
    "last_modified": "Fri, 18 Dec 2026 16:32:31 GMT",
    "published_date": "2026-12-18",
    "fetched_at": "2026-12-22T23:56:59Z",
    "index_built_at": "2026-12-22T23:57:30Z",
    "entry_count": 19635,
    "alias_count": 20245,
    "program_count": 72,
    "digital_currency_address_count": 1079,
    "type_counts": {
      "individual": 7603,
      "entity": 10133,
      "vessel": 1556,
      "aircraft": 343
    },
    "partial": false,
    "sources_failed": [],
    "cache_age_seconds": 0.4,
    "cache_ttl_seconds": 3600.0,
    "cache_expires_in_seconds": 3599.6
  },
  "evidence": {
    "sources_checked": [
      "sdn.csv",
      "alt.csv",
      "sdn_comments.csv"
    ],
    "sources_failed": [],
    "file_requests": 0
  },
  "disclaimer": "Screening result derived from the public U.S. Treasury OFAC Specially Designated Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an informational compliance aid, not legal advice and not a determination of sanctions liability. Fuzzy matches require human verification against the official OFAC record (date of birth, nationality, address, identifiers) before any transaction decision. The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, UK OFSI, EU consolidated list, etc.) — screen against the others where required. Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury.",
  "programs_truncated_in_doc": true
}
```

`GET /v1/programs?q=iran` → `programs_returned` **12**: `IFSR`, `IRAN-EO13902`, `IRAN`, `IRAN-EO13846`, `IRAN-HR`, `IRAN-EO13876`, `IRAN-EO13871`, `IRAN-CON-ARMS-EO`, `IRAN-TRA`, `IFCA`, `CAATSA - IRAN`, `HRIT-IR`

## 12. Error responses

`POST /v1/screen` with `{}` → HTTP 422:

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": [
        "body",
        "name"
      ],
      "msg": "Field required",
      "input": {}
    }
  ]
}
```

`POST /v1/screen` with `{"name": "   "}` → HTTP 422:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body",
        "name"
      ],
      "msg": "Value error, `name` must not be blank.",
      "input": "   ",
      "ctx": {
        "error": {}
      }
    }
  ]
}
```

`POST /v1/screen` with an unknown program filter → HTTP 422:

```json
{
  "detail": "Unknown OFAC program filter `NOPE`. Call GET /v1/programs for the exact program codes (e.g. `RUSSIA-EO14024`, `SDGT`, `DPRK`, `IRAN`)."
}
```

`POST /v1/screen` with an invalid `entity_type` → HTTP 422:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body",
        "entity_type"
      ],
      "msg": "Value error, `entity_type` must be one of: individual, entity, vessel, aircraft.",
      "input": "company",
      "ctx": {
        "error": {}
      }
    }
  ]
}
```

`POST /v1/batch-screen` with 51 names → HTTP 422:

```json
{
  "detail": [
    {
      "type": "too_long",
      "loc": [
        "body",
        "names"
      ],
      "msg": "List should have at most 50 items after validation, not 51",
      "input": [
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a"
      ],
      "ctx": {
        "field_type": "List",
        "max_length": 50,
        "actual_length": 51
      }
    }
  ]
}
```

Validation failures return HTTP **422** (`detail` string or Pydantic error list); when `RAPIDAPI_PROXY_SECRET` is configured, a missing/invalid `X-RapidAPI-Proxy-Secret` returns **401**; when the OFAC download is unreachable or returns an unusable response, the API returns **503**. If only `alt.csv` or `sdn_comments.csv` fails, screening still works with `list_meta.partial: true` and the failed file listed in `list_meta.sources_failed`.

## 13. Reproduce

```bash
cd monetization_2500/rapidapi-08-ofac-screening
python3 -m pytest -q                  # 53 tests (48 mocked/unit + 5 live)
python3 -m pytest -q -m 'not live'    # mocked/unit only (offline)
uvicorn app.main:app --reload --port 8000
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/v1/screen \
  -H 'Content-Type: application/json' \
  -d '{"name": "Vladimir Putin"}'
curl -s 'http://127.0.0.1:8000/v1/programs'
```
