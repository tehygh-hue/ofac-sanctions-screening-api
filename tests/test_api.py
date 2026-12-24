"""pytest suite for the US Sanctions & OFAC SDN Screening API.

- Unit tests: name normalization/tokenization, token similarity, match scoring,
  decision bands, OFAC CSV parsing and index building (deterministic).
- Integration tests: FastAPI endpoints with the OFAC SDN CSV exports mocked
  through ``httpx.MockTransport`` using trimmed fixtures captured from the
  official Treasury downloads (sdn.csv, alt.csv, sdn_comments.csv).
- Live smoke tests (``@pytest.mark.live``): hit the real OFAC SDN endpoints
  through the running app. Deselect with ``-m "not live"``.
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app, get_source_client
from app.screening import (
    BLOCK_THRESHOLD,
    DECISION_BLOCK,
    DECISION_CLEAR,
    DECISION_REVIEW,
    DEFAULT_MIN_SCORE,
    EXACT_TOKEN_SUBSET_SCORE,
    REVIEW_THRESHOLD,
    SdnIndex,
    build_index,
    clear_index,
    decision_for_score,
    normalize_name,
    parse_alt_csv,
    parse_comments_csv,
    parse_sdn_csv,
    score_name_pair,
    token_similarity,
    tokenize,
)
from app.sources import (
    ALT_URL,
    COMMENTS_URL,
    SDN_URL,
    SourceClient,
    TTLCache,
    clear_cache,
)

FIXTURES = Path(__file__).parent / "fixtures"
SDN_CSV = (FIXTURES / "sdn_sample.csv").read_text(encoding="utf-8")
ALT_CSV = (FIXTURES / "alt_sample.csv").read_text(encoding="utf-8")
COMMENTS_CSV = (FIXTURES / "comments_sample.csv").read_text(encoding="utf-8")

LAST_MODIFIED = "Fri, 18 Dec 2026 16:32:31 GMT"


# --------------------------------------------------------------------------- #
# Mock OFAC CSV endpoints
# --------------------------------------------------------------------------- #
class FakeSources:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail_hosts: set[str] = set()
        self.fail_url_parts: dict[str, int] = {}
        self.transient_500: dict[str, int] = {}

    def handle(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.calls.append(url)
        if "all" in self.fail_hosts or (request.url.host or "") in self.fail_hosts:
            raise httpx.ConnectError("simulated upstream failure", request=request)
        for part, status in self.fail_url_parts.items():
            if part in url:
                return httpx.Response(status, json={"error": "simulated failure"})
        for part, count in list(self.transient_500.items()):
            if part in url and count > 0:
                self.transient_500[part] = count - 1
                return httpx.Response(500, text="transient error")
        if url == SDN_URL:
            return httpx.Response(
                200,
                content=SDN_CSV.encode("latin-1"),
                headers={"content-type": "text/csv", "last-modified": LAST_MODIFIED},
            )
        if url == ALT_URL:
            return httpx.Response(
                200,
                content=ALT_CSV.encode("latin-1"),
                headers={"content-type": "text/csv", "last-modified": LAST_MODIFIED},
            )
        if url == COMMENTS_URL:
            return httpx.Response(
                200,
                content=COMMENTS_CSV.encode("latin-1"),
                headers={"content-type": "text/csv", "last-modified": LAST_MODIFIED},
            )
        return httpx.Response(599, json={"error": f"unexpected {url}"})


@pytest.fixture(autouse=True)
def _clear_caches(request):
    if request.node.get_closest_marker("live"):
        # Live smoke tests share one real OFAC download across the module run.
        yield
        return
    clear_cache()
    clear_index()
    yield
    clear_cache()
    clear_index()


@pytest.fixture
def fake() -> FakeSources:
    return FakeSources()


@pytest.fixture
def client(fake: FakeSources):
    http = httpx.Client(
        transport=httpx.MockTransport(fake.handle), headers={"User-Agent": "pytest"}
    )

    def _override():
        yield SourceClient(http)

    app.dependency_overrides[get_source_client] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    http.close()


@pytest.fixture
def mock_source(fake: FakeSources) -> SourceClient:
    http = httpx.Client(
        transport=httpx.MockTransport(fake.handle), headers={"User-Agent": "pytest"}
    )
    yield SourceClient(http)
    http.close()


@pytest.fixture
def index(mock_source: SourceClient) -> SdnIndex:
    return build_index(mock_source)


# --------------------------------------------------------------------------- #
# Unit tests — normalization & similarity
# --------------------------------------------------------------------------- #
def test_normalize_name():
    assert normalize_name("  Putin,  Vladimir   Vladimirovich ") == "PUTIN VLADIMIR VLADIMIROVICH"
    assert normalize_name("Sberbank-of-Russia (PJSC)") == "SBERBANK OF RUSSIA PJSC"
    assert normalize_name("Société Générale") == "SOCIETE GENERALE"
    assert normalize_name("O'NEILL & CO.") == "O NEILL CO"
    assert normalize_name("") == ""
    assert normalize_name(None) == ""


def test_tokenize_strips_legal_suffixes_and_stopwords():
    assert tokenize("Sberbank of Russia PJSC") == ("SBERBANK", "RUSSIA")
    assert tokenize("GAZPROMBANK JOINT STOCK COMPANY") == ("GAZPROMBANK", "JOINT", "STOCK")
    assert tokenize("The Acme Group Inc") == ("ACME", "GROUP")
    assert tokenize("Private Military Company 'Wagner'") == ("PRIVATE", "MILITARY", "WAGNER")
    # If everything is a suffix, keep the raw tokens.
    assert tokenize("LLC") == ("LLC",)
    assert tokenize("") == ()


def test_token_similarity():
    assert token_similarity("putin", "putin") == 1.0
    assert token_similarity("putin", "puten") == pytest.approx(0.8)
    assert token_similarity("vladimir", "vladmir") == pytest.approx(0.875)
    assert token_similarity("v", "vladimir") == pytest.approx(0.6)
    # Below the 0.70 floor -> 0
    assert token_similarity("gazprom", "gazprombank") == 0.0
    assert token_similarity("ali", "hassan") == 0.0
    assert token_similarity("", "x") == 0.0


def test_score_name_pair_exact_normalized():
    score, bd = score_name_pair("EP GOL", ("EP", "GOL"), "EP GOL", ("EP", "GOL"))
    assert score == 100
    assert bd["method"] == "exact_normalized"


def test_score_name_pair_exact_token_set_is_order_insensitive():
    q_norm = normalize_name("Vladimir Vladimirovich Putin")
    q_tokens = tokenize("Vladimir Vladimirovich Putin")
    c_norm = normalize_name("PUTIN, Vladimir Vladimirovich")
    c_tokens = tokenize("PUTIN, Vladimir Vladimirovich")
    score, bd = score_name_pair(q_norm, q_tokens, c_norm, c_tokens)
    assert score == 100
    assert bd["method"] == "exact_token_set"


def test_score_name_pair_exact_token_subset():
    q_norm = normalize_name("Vladimir Putin")
    q_tokens = tokenize("Vladimir Putin")
    c_norm = normalize_name("PUTIN, Vladimir Vladimirovich")
    c_tokens = tokenize("PUTIN, Vladimir Vladimirovich")
    score, bd = score_name_pair(q_norm, q_tokens, c_norm, c_tokens)
    assert score == EXACT_TOKEN_SUBSET_SCORE == 94
    assert bd["method"] == "exact_token_subset"


def test_score_name_pair_fuzzy_typo_manual_review_band():
    q_norm = normalize_name("Vladmir Vladimirovich")
    q_tokens = tokenize("Vladmir Vladimirovich")
    c_norm = normalize_name("PUTIN, Vladimir Vladimirovich")
    c_tokens = tokenize("PUTIN, Vladimir Vladimirovich")
    score, bd = score_name_pair(q_norm, q_tokens, c_norm, c_tokens)
    assert bd["method"] == "fuzzy_token_weighted"
    assert 65 <= score < BLOCK_THRESHOLD
    assert decision_for_score(score) == DECISION_REVIEW


def test_score_name_pair_single_letter_candidate_does_not_match():
    # "ACME" must not match the single-letter token "A" in "A WEE TRADING".
    q_norm = normalize_name("Acme Trading LLC")
    q_tokens = tokenize("Acme Trading LLC")
    c_norm = normalize_name("A WEE TRADING CO LTD")
    c_tokens = tokenize("A WEE TRADING CO LTD")
    score, _ = score_name_pair(q_norm, q_tokens, c_norm, c_tokens)
    assert score < REVIEW_THRESHOLD


def test_score_name_pair_unrelated_is_low():
    q_norm = normalize_name("Totally Unrelated Company XYZ")
    q_tokens = tokenize("Totally Unrelated Company XYZ")
    c_norm = normalize_name("PUTIN, Vladimir Vladimirovich")
    c_tokens = tokenize("PUTIN, Vladimir Vladimirovich")
    score, _ = score_name_pair(q_norm, q_tokens, c_norm, c_tokens)
    assert score < REVIEW_THRESHOLD


def test_decision_bands():
    assert decision_for_score(100) == DECISION_BLOCK
    assert decision_for_score(BLOCK_THRESHOLD) == DECISION_BLOCK
    assert decision_for_score(BLOCK_THRESHOLD - 1) == DECISION_REVIEW
    assert decision_for_score(REVIEW_THRESHOLD) == DECISION_REVIEW
    assert decision_for_score(REVIEW_THRESHOLD - 1) == DECISION_CLEAR
    assert decision_for_score(0) == DECISION_CLEAR
    assert decision_for_score(None) == DECISION_CLEAR


# --------------------------------------------------------------------------- #
# Unit tests — CSV parsing & index building
# --------------------------------------------------------------------------- #
def test_parse_sdn_csv_rows_and_sentinels():
    rows = parse_sdn_csv(SDN_CSV)
    assert len(rows) == 17
    by = {r["ent_num"]: r for r in rows}
    putin = by["35096"]
    assert putin["name"] == "PUTIN, Vladimir Vladimirovich"
    assert putin["sdn_type"] == "individual"
    assert putin["programs"] == ["RUSSIA-EO14024"]
    assert "President of the Russian Federation" in putin["title"]
    assert putin["call_sign"] is None
    assert putin["vessel_type"] is None
    # "-0-" -> entity
    gazprombank = by["17016"]
    assert gazprombank["sdn_type"] == "entity"
    # programs are split on "] ["
    assert gazprombank["programs"] == ["UKRAINE-EO13662", "RUSSIA-EO14024"]
    assert by["4632"]["programs"] == ["IRAN", "SDGT", "IRGC", "IFSR"]
    assert by["4243"]["sdn_type"] == "vessel"
    assert by["4243"]["vessel_type"] == "General Cargo"
    assert by["15432"]["sdn_type"] == "aircraft"
    assert by["4238"]["call_sign"] == "CL2192"


def test_parse_alt_and_comments_csv():
    alts = parse_alt_csv(ALT_CSV)
    assert len(alts["17018"]) == 10
    types = {a["alt_type"] for a in alts["17018"]}
    assert types == {"aka", "fka"}
    assert any(a["name"] == "SBERBANK OF RUSSIA" for a in alts["17018"])
    assert len(alts["10923"]) == 95
    assert alts["35096"][0]["name"] == "PUTIN, Vladimir"

    comments = parse_comments_csv(COMMENTS_CSV)
    assert set(comments) == {"17016", "17018", "18647", "22985", "36025"}
    assert "Digital Currency Address" in comments["18647"]


def test_build_index_counts_and_meta(index: SdnIndex):
    assert len(index.entries) == 17
    meta = index.meta
    assert meta["entry_count"] == 17
    assert meta["alias_count"] == 147
    assert meta["partial"] is False
    assert meta["sources_failed"] == []
    assert meta["last_modified"] == LAST_MODIFIED
    assert meta["published_date"] == "2026-12-18"
    assert meta["fetched_at"].endswith("Z")
    assert meta["program_count"] == len(index.program_counts)
    assert meta["digital_currency_address_count"] > 50
    assert meta["type_counts"]["vessel"] == 2
    assert meta["type_counts"]["aircraft"] == 1
    assert meta["type_counts"]["individual"] == 3
    assert meta["type_counts"]["entity"] == 11


def test_build_index_merges_comments_and_parses_identifiers(index: SdnIndex):
    by = {e.ent_num: e for e in index.entries}
    # 36025 GARANTEX: base remarks + extended comments (more crypto addresses).
    garantex = by["36025"]
    assert "garantex.io" in garantex.remarks
    assert any(a["address"] == "TJkBr9TZ1xBeJoF7RNWqyEMbYqVJ6fXXHR" for a in garantex.digital_currency_addresses)
    assert any(a["currency"] == "XBT" and a["address"] == "3Lpoy53K625zVeE47ZasiG5jGkAxJ27kh1" for a in garantex.digital_currency_addresses)
    assert garantex.imo_number is None

    markazi = by["4632"]
    assert {"currency": "TRX", "address": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"} in markazi.digital_currency_addresses

    ebano = by["4243"]
    assert ebano.imo_number == "7406784"
    assert "IMO 7406784" in ebano.remarks

    assert by["35096"].official_profile_url == "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
    # Indexes
    assert any(index.entries[i].ent_num == "4632" for i in index.address_index["TNIQ9AXBP9EJUQHDHRWRFVAA8U3GUQZH81"])
    assert [index.entries[i].ent_num for i in index.imo_index["7406784"]] == ["4243"]
    assert [index.entries[i].ent_num for i in index.callsign_index["CL2192"]] == ["4238"]
    # Token postings cover aliases too (alias-only token "ISISK" on 18647).
    assert "ISISK" in index.token_postings
    assert any(index.entries[i].ent_num == "18647" for i in index.token_postings["ISISK"])


def test_program_catalog(index: SdnIndex):
    rows = index.program_list()
    codes = [r["program"] for r in rows]
    assert "RUSSIA-EO14024" in codes
    assert "SDGT" in codes
    assert codes[0] == "SDGT"  # most entries in this fixture
    russia = next(r for r in rows if r["program"] == "RUSSIA-EO14024")
    assert russia["entry_count"] == 6
    assert russia["label"]
    assert russia["family"] == "RUSSIA"
    guarded = next(r for r in rows if r["program"] == "IRAN-EO13902") if "IRAN-EO13902" in codes else None
    assert guarded is None or guarded["family"] == "IRAN"
    assert rows == sorted(rows, key=lambda r: (-r["entry_count"], r["program"]))


def test_build_index_partial_when_alt_fails(fake: FakeSources, mock_source: SourceClient):
    fake.fail_url_parts["alt.csv"] = 403
    idx = build_index(mock_source)
    assert idx.meta["partial"] is True
    assert any("alt.csv" in msg for msg in idx.meta["sources_failed"])
    assert idx.meta["alias_count"] == 0
    assert idx.meta["entry_count"] == 17


def test_build_index_retries_transient_500(fake: FakeSources, mock_source: SourceClient):
    fake.transient_500["sdn.csv"] = 1
    idx = build_index(mock_source)
    assert idx.meta["entry_count"] == 17
    assert any("sdn.csv" in u for u in fake.calls)


def test_ttl_cache_expires():
    cache = TTLCache()
    cache.set("k", "v", 0.05)
    assert cache.get("k") == "v"
    time.sleep(0.08)
    assert cache.get("k") is not cache  # sentinel
    with pytest.raises(TypeError):
        len(cache.get("k"))  # the internal _MISSING sentinel


# --------------------------------------------------------------------------- #
# Integration tests — endpoints
# --------------------------------------------------------------------------- #
def _assert_envelope(payload: dict[str, Any], endpoint: str) -> None:
    assert payload["api_version"] == "1.0.0"
    assert payload["service"] == "ofac-screening-api"
    assert payload["endpoint"] == endpoint
    assert len(payload["request_id"]) == 12
    assert payload["generated_at"].endswith("Z")


def test_health_and_root_and_openapi(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    h = r.json()
    assert h["status"] == "ok"
    assert h["service"] == "ofac-screening-api"
    assert "ofac_sdn_csv" in h["sources"]

    r = client.get("/")
    assert r.status_code == 200
    root = r.json()
    assert "POST /v1/screen" in root["endpoints"]
    assert "POST /v1/batch-screen" in root["endpoints"]
    assert "GET /v1/programs" in root["endpoints"]
    assert root["screening_model"]["decision_thresholds"][DECISION_BLOCK] == "top match_score >= 85"

    spec = client.get("/openapi.json").json()
    assert spec["openapi"].startswith("3.1")
    ops = {path: sorted(methods) for path, methods in spec["paths"].items()}
    assert "/v1/screen" in ops and "/v1/batch-screen" in ops and "/v1/programs" in ops
    op_ids = {
        spec["paths"][path][method]["operationId"]
        for path in spec["paths"]
        for method in spec["paths"][path]
        if method in ("get", "post")
    }
    assert {"service_index", "health_check", "ofac_screen", "ofac_batch_screen", "ofac_programs"} <= op_ids


def test_screen_block_putin(client: TestClient):
    r = client.post("/v1/screen", json={"name": "Vladimir Putin"})
    assert r.status_code == 200
    d = r.json()
    _assert_envelope(d, "screen")
    assert d["screening_decision"] == DECISION_BLOCK
    assert d["top_match_score"] >= 94
    top = d["matches"][0]
    assert top["ent_num"] == "35096"
    assert top["sdn_name"] == "PUTIN, Vladimir Vladimirovich"
    assert top["sdn_type"] == "individual"
    assert top["programs"] == ["RUSSIA-EO14024"]
    assert top["official_profile_url"] == "https://sanctionssearch.ofac.treas.gov/Details.aspx?id=35096"
    assert "DOB 07 Oct 1952" in top["remarks"]
    assert d["decision_guidance"]
    assert d["decision_rationale"]
    assert d["query"]["normalized_name"] == "VLADIMIR PUTIN"
    assert d["query"]["query_tokens"] == ["VLADIMIR", "PUTIN"]
    assert d["list_meta"]["entry_count"] == 17
    assert d["list_meta"]["last_modified"] == LAST_MODIFIED
    assert d["evidence"]["sources_checked"] == ["sdn.csv", "alt.csv", "sdn_comments.csv"]
    assert d["evidence"]["sources_failed"] == []
    assert "screened" in d["disclaimer"].lower() or "screening" in d["disclaimer"].lower()


def test_screen_non_latin_script_is_manual_review_not_clear(client: TestClient):
    r = client.post("/v1/screen", json={"name": "Владимир Путин"})
    assert r.status_code == 200
    d = r.json()
    _assert_envelope(d, "screen")
    assert d["screening_decision"] == DECISION_REVIEW
    assert d["evidence"]["non_latin_query"] is True
    assert d["matches"] == []
    assert "MANUAL_REVIEW" in d["decision_rationale"][0]


def test_screen_exact_normalized_name(client: TestClient):
    r = client.post(
        "/v1/screen",
        json={"name": "PUTIN, Vladimir Vladimirovich", "include_aliases": False},
    )
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    assert d["matches"][0]["match_score"] == 100
    assert d["matches"][0]["match_type"] == "exact_normalized"
    assert d["matches"][0]["matched_alias"] is False


def test_screen_alias_hit(client: TestClient):
    r = client.post("/v1/screen", json={"name": "SBERBANK OF RUSSIA"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    top = d["matches"][0]
    assert top["ent_num"] == "17018"
    assert top["match_score"] == 100
    assert top["matched_alias"] is True
    assert top["alias_type"] == "aka"
    assert top["matched_name"].upper() == "SBERBANK OF RUSSIA"
    assert "RUSSIA-EO14024" in top["programs"]
    assert top["alias_count"] == 10
    assert top["aliases_sample"]


def test_screen_include_aliases_false_uses_primary_only(client: TestClient):
    r = client.post(
        "/v1/screen",
        json={"name": "SBERBANK OF RUSSIA", "include_aliases": False},
    )
    d = r.json()
    assert r.status_code == 200
    top = d["matches"][0]
    assert top["ent_num"] == "17018"
    assert top["matched_alias"] is False
    assert top["match_type"] == "exact_token_subset"
    assert top["match_score"] == 94


def test_screen_fuzzy_typo_is_manual_review(client: TestClient):
    r = client.post("/v1/screen", json={"name": "Vladmir Vladimirovich"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_REVIEW
    top = d["matches"][0]
    assert top["ent_num"] == "35096"
    assert top["match_score"] == 84
    assert top["match_type"] == "fuzzy_token_weighted"
    assert top["score_breakdown"]["token_dice"] == 0.75
    assert top["score_breakdown"]["query_coverage"] == 0.9375
    assert any(m["similarity"] == 0.875 for m in top["score_breakdown"]["matched_tokens"])


def test_screen_clear_unrelated_name(client: TestClient):
    r = client.post("/v1/screen", json={"name": "Totally Unrelated Company XYZ"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_CLEAR
    assert d["top_match_score"] == 0
    assert d["matches"] == []
    assert d["match_count"] == 0
    assert d["evidence"]["candidates_scored"] >= 0


def test_screen_acme_trading_is_clear(client: TestClient):
    # "Acme Trading LLC" must not hit "A WEE TRADING CO LTD" through the letter "A".
    r = client.post("/v1/screen", json={"name": "Acme Trading LLC"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_CLEAR


def test_screen_min_score_filters_hits(client: TestClient):
    # "V. Putin" is an initial + surname fuzzy match (80 -> MANUAL_REVIEW by default).
    r = client.post("/v1/screen", json={"name": "V. Putin"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_REVIEW
    assert d["top_match_score"] == 80

    r = client.post("/v1/screen", json={"name": "V. Putin", "min_score": 85})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_CLEAR
    assert d["matches"] == []


def test_screen_entity_type_filter(client: TestClient):
    r = client.post("/v1/screen", json={"name": "EBANO", "entity_type": "vessel"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    assert d["matches"][0]["sdn_name"] == "EBANO"
    assert d["matches"][0]["sdn_type"] == "vessel"

    r = client.post("/v1/screen", json={"name": "EBANO", "entity_type": "entity"})
    d = r.json()
    assert d["screening_decision"] == DECISION_CLEAR
    assert d["top_match_score"] < REVIEW_THRESHOLD
    assert all(m["sdn_type"] == "entity" for m in d["matches"])

    r = client.post("/v1/screen", json={"name": "EBANO", "entity_type": "entity", "min_score": 65})
    assert r.json()["matches"] == []


def test_screen_program_filter_exact_and_prefix(client: TestClient):
    r = client.post("/v1/screen", json={"name": "Bank Markazi", "program": "IRAN"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    assert d["matches"][0]["ent_num"] == "4632"
    assert d["query"]["program"] == "IRAN"

    r = client.post("/v1/screen", json={"name": "Bank Markazi", "program": "iran"})
    assert r.json()["screening_decision"] == DECISION_BLOCK

    r = client.post("/v1/screen", json={"name": "Bank Markazi", "program": "DPRK"})
    d = r.json()
    assert d["screening_decision"] == DECISION_CLEAR
    assert d["matches"] == []

    r = client.post("/v1/screen", json={"name": "Sberbank", "program": "RUSSIA-EO14024"})
    d = r.json()
    assert d["screening_decision"] == DECISION_BLOCK
    assert d["matches"][0]["ent_num"] == "17018"


def test_screen_unknown_program_is_422(client: TestClient):
    r = client.post("/v1/screen", json={"name": "Putin", "program": "NOPE"})
    assert r.status_code == 422
    assert "Unknown OFAC program filter" in r.json()["detail"]


def test_screen_crypto_address_exact(client: TestClient):
    addr = "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"
    r = client.post("/v1/screen", json={"name": addr})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    top = d["matches"][0]
    assert top["ent_num"] == "4632"
    assert top["match_score"] == 100
    assert top["match_type"] == "digital_currency_address"
    assert top["matched_name"] == addr
    assert {"currency": "TRX", "address": addr} in top["digital_currency_addresses"]
    assert d["evidence"]["identifier_hits"] == 1


def test_screen_crypto_address_from_extended_comments(client: TestClient):
    # This address only exists in sdn_comments.csv for ISIL KHORASAN (18647).
    addr = "TVXHp8bMrpRd5HGy3w1yu9f87qwRrMHFp8"
    r = client.post("/v1/screen", json={"name": addr})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    top = d["matches"][0]
    assert top["ent_num"] == "18647"
    assert top["match_type"] == "digital_currency_address"


def test_screen_imo_number_exact(client: TestClient):
    r = client.post("/v1/screen", json={"name": "7406784"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    top = d["matches"][0]
    assert top["ent_num"] == "4243"
    assert top["sdn_name"] == "EBANO"
    assert top["match_type"] == "imo_number"
    assert top["imo_number"] == "7406784"
    assert top["vessel_type"] == "General Cargo"


def test_screen_call_sign_exact(client: TestClient):
    r = client.post("/v1/screen", json={"name": "CL2192"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    top = d["matches"][0]
    assert top["ent_num"] == "4238"
    assert top["sdn_name"] == "MAR AZUL"
    assert top["match_type"] == "call_sign"


def test_screen_aircraft_tail_number(client: TestClient):
    r = client.post("/v1/screen", json={"name": "EP-GOL"})
    d = r.json()
    assert r.status_code == 200
    assert d["screening_decision"] == DECISION_BLOCK
    top = d["matches"][0]
    assert top["ent_num"] == "15432"
    assert top["sdn_type"] == "aircraft"
    assert top["match_score"] == 100
    assert top["match_type"] == "exact_normalized"


def test_screen_limit_and_truncation(client: TestClient):
    r = client.post("/v1/screen", json={"name": "Wagner", "limit": 1})
    d = r.json()
    assert r.status_code == 200
    assert d["matches_returned"] == 1
    assert d["match_count"] >= 2
    assert d["matches_truncated"] is True
    assert len(d["matches"]) == 1


def test_screen_validation_errors(client: TestClient):
    assert client.post("/v1/screen", json={}).status_code == 422
    assert client.post("/v1/screen", json={"name": "   "}).status_code == 422
    assert client.post("/v1/screen", json={"name": "x", "entity_type": "company"}).status_code == 422
    assert client.post("/v1/screen", json={"name": "x", "min_score": 101}).status_code == 422
    assert client.post("/v1/screen", json={"name": "x", "limit": 0}).status_code == 422
    assert client.post("/v1/screen", json={"name": "x", "limit": 26}).status_code == 422


def test_screen_empty_token_name_is_422(client: TestClient):
    r = client.post("/v1/screen", json={"name": "---***---"})
    assert r.status_code == 422
    assert "letter or digit" in r.json()["detail"]


def test_batch_screen(client: TestClient):
    r = client.post(
        "/v1/batch-screen",
        json={"names": ["Vladimir Putin", "Acme Trading LLC", "Gazprombank", "V. Putin"]},
    )
    assert r.status_code == 200
    d = r.json()
    _assert_envelope(d, "batch_screen")
    results = d["results"]
    assert [x["name"] for x in results] == ["Vladimir Putin", "Acme Trading LLC", "Gazprombank", "V. Putin"]
    decisions = [x["screening_decision"] for x in results]
    assert decisions[0] == DECISION_BLOCK
    assert decisions[1] == DECISION_CLEAR
    assert decisions[2] == DECISION_BLOCK
    assert decisions[3] == DECISION_REVIEW
    s = d["summary"]
    assert s["total_screened"] == 4
    assert s["block_and_escalate"] == 2
    assert s["manual_review"] == 1
    assert s["clear"] == 1
    assert s["with_matches"] == 3
    assert s["max_match_score"] == 100
    assert results[0]["matches"][0]["ent_num"] == "35096"
    assert d["list_meta"]["entry_count"] == 17
    assert d["query"]["limit"] == 3


def test_batch_screen_50_limit(client: TestClient):
    names50 = [f"Unrelated Name Number {i}" for i in range(50)]
    r = client.post("/v1/batch-screen", json={"names": names50})
    assert r.status_code == 200
    assert r.json()["summary"]["total_screened"] == 50

    r = client.post("/v1/batch-screen", json={"names": names50 + ["One More"]})
    assert r.status_code == 422

    r = client.post("/v1/batch-screen", json={"names": []})
    assert r.status_code == 422


def test_batch_screen_blank_entry_is_422(client: TestClient):
    r = client.post("/v1/batch-screen", json={"names": ["Vladimir Putin", "   "]})
    assert r.status_code == 422
    r = client.post("/v1/batch-screen", json={"names": "Vladimir Putin"})
    assert r.status_code == 422


def test_batch_screen_shared_filters(client: TestClient):
    r = client.post(
        "/v1/batch-screen",
        json={"names": ["EBANO", "EP-GOL", "PUTIN, Vladimir Vladimirovich"], "entity_type": "vessel"},
    )
    d = r.json()
    assert r.status_code == 200
    assert [x["screening_decision"] for x in d["results"]] == [DECISION_BLOCK, DECISION_CLEAR, DECISION_CLEAR]


def test_programs_endpoint(client: TestClient):
    r = client.get("/v1/programs")
    assert r.status_code == 200
    d = r.json()
    _assert_envelope(d, "programs")
    assert d["total_entries"] == 17
    codes = [p["program"] for p in d["programs"]]
    assert "RUSSIA-EO14024" in codes
    assert "SDGT" in codes
    assert "DPRK4" in codes
    assert d["program_count"] == len(codes)
    russia = next(p for p in d["programs"] if p["program"] == "RUSSIA-EO14024")
    assert russia["entry_count"] == 6
    assert russia["family"] == "RUSSIA"
    assert russia["label"] == "Russia-related sanctions (E.O. 14024)"
    assert d["list_meta"]["published_date"] == "2026-12-18"

    r = client.get("/v1/programs", params={"q": "iran"})
    d2 = r.json()
    codes2 = [p["program"] for p in d2["programs"]]
    assert "IRAN" in codes2
    assert "RUSSIA-EO14024" not in codes2
    assert d2["programs_returned"] == len(codes2) < d["program_count"]


def test_openapi_media_type_examples_and_no_proxy_header_param(client: TestClient):
    spec = client.get("/openapi.json").json()
    # X-RapidAPI-Proxy-Secret must not be advertised as an input parameter in the public schema
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            if method not in ("get", "post"):
                continue
            for param in op.get("parameters", []):
                assert param.get("name") != "X-RapidAPI-Proxy-Secret", (path, method)

    # Every operation carries a media-type level response example; POST endpoints also a request example
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            if method not in ("get", "post"):
                continue
            content = op["responses"]["200"]["content"]["application/json"]
            assert "example" in content, (path, method)
            assert isinstance(content["example"], dict)

    screen = spec["paths"]["/v1/screen"]["post"]
    body_content = screen["requestBody"]["content"]["application/json"]
    assert body_content["example"]["name"] == "Vladimir Putin"
    assert body_content["schema"]  # schema is still present alongside the example
    ex = screen["responses"]["200"]["content"]["application/json"]["example"]
    assert ex["screening_decision"] == "BLOCK_AND_ESCALATE"
    assert ex["top_match_score"] == 100
    assert ex["match_count"] == 1

    batch = spec["paths"]["/v1/batch-screen"]["post"]
    assert batch["requestBody"]["content"]["application/json"]["example"]["names"]
    assert batch["responses"]["200"]["content"]["application/json"]["example"]["summary"]["total_screened"] == 3


def test_static_openapi_doc_matches_app(client: TestClient):
    static = json.loads((Path(__file__).resolve().parent.parent / "docs" / "openapi.json").read_text(encoding="utf-8"))
    live = client.get("/openapi.json").json()
    assert static == live


def test_proxy_secret_guard(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RAPIDAPI_PROXY_SECRET", "s3cret")
    assert client.post("/v1/screen", json={"name": "Vladimir Putin"}).status_code == 401
    r = client.post(
        "/v1/screen",
        json={"name": "Vladimir Putin"},
        headers={"X-RapidAPI-Proxy-Secret": "s3cret"},
    )
    assert r.status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/v1/programs").status_code == 401


def test_upstream_failure_returns_503(client: TestClient, fake: FakeSources):
    fake.fail_hosts.add("www.treasury.gov")
    r = client.post("/v1/screen", json={"name": "Vladimir Putin"})
    assert r.status_code == 503
    assert "OFAC" in r.json()["detail"]


def test_partial_index_when_aliases_fail(client: TestClient, fake: FakeSources):
    fake.fail_url_parts["alt.csv"] = 403
    r = client.post("/v1/screen", json={"name": "Vladimir Putin"})
    d = r.json()
    assert r.status_code == 200
    assert d["list_meta"]["partial"] is True
    assert any("alt.csv" in m for m in d["list_meta"]["sources_failed"])
    assert d["matches"][0]["ent_num"] == "35096"


def test_index_cache_avoids_refetch(client: TestClient, fake: FakeSources):
    client.post("/v1/screen", json={"name": "Vladimir Putin"})
    first_calls = len(fake.calls)
    assert first_calls == 3
    client.post("/v1/screen", json={"name": "Gazprombank"})
    client.post("/v1/batch-screen", json={"names": ["Sberbank", "Rosneft"]})
    client.get("/v1/programs")
    assert len(fake.calls) == first_calls


def test_concurrent_first_requests_build_index_once(fake: FakeSources):
    http = httpx.Client(
        transport=httpx.MockTransport(fake.handle), headers={"User-Agent": "pytest"}
    )

    from app.screening import get_index

    results: list[int] = []
    errors: list[Exception] = []

    def worker():
        try:
            idx, _ = get_index(SourceClient(http))
            results.append(len(idx.entries))
        except Exception as exc:  # pragma: no cover
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    http.close()
    assert not errors
    assert results == [17, 17, 17, 17]
    assert len(fake.calls) == 3


# --------------------------------------------------------------------------- #
# Live smoke tests — real OFAC SDN downloads
# --------------------------------------------------------------------------- #
@pytest.mark.live
def test_live_health():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


@pytest.mark.live
def test_live_screen_putin_and_list_meta():
    with TestClient(app) as client:
        r = client.post("/v1/screen", json={"name": "Vladimir Putin"})
        assert r.status_code == 200
        d = r.json()
        assert d["screening_decision"] == DECISION_BLOCK
        top = d["matches"][0]
        assert "PUTIN" in top["sdn_name"].upper()
        assert "RUSSIA-EO14024" in top["programs"]
        assert top["match_score"] >= 94
        meta = d["list_meta"]
        assert meta["entry_count"] > 15000
        assert meta["alias_count"] > 15000
        assert meta["last_modified"]
        assert meta["published_date"]
        assert meta["partial"] is False
        assert d["evidence"]["sources_checked"] == ["sdn.csv", "alt.csv", "sdn_comments.csv"]


@pytest.mark.live
def test_live_screen_fuzzy_typo_and_clear():
    with TestClient(app) as client:
        r = client.post("/v1/screen", json={"name": "Vladmir Vladimirovich"})
        assert r.status_code == 200
        d = r.json()
        assert d["screening_decision"] in (DECISION_REVIEW, DECISION_BLOCK)
        assert 65 <= d["top_match_score"] < 100
        assert any("PUTIN" in m["sdn_name"].upper() for m in d["matches"])

        r = client.post("/v1/screen", json={"name": "Totally Unrelated Company XYZ 98765"})
        assert r.status_code == 200
        assert r.json()["screening_decision"] == DECISION_CLEAR


@pytest.mark.live
def test_live_screen_identifier_exact_matches():
    with TestClient(app) as client:
        r = client.post("/v1/screen", json={"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"})
        assert r.status_code == 200
        d = r.json()
        assert d["screening_decision"] == DECISION_BLOCK
        assert d["matches"][0]["match_type"] == "digital_currency_address"
        assert d["matches"][0]["match_score"] == 100

        r = client.post("/v1/screen", json={"name": "7406784"})
        assert r.status_code == 200
        d = r.json()
        assert d["screening_decision"] == DECISION_BLOCK
        assert d["matches"][0]["match_type"] == "imo_number"


@pytest.mark.live
def test_live_batch_and_programs():
    with TestClient(app) as client:
        r = client.post(
            "/v1/batch-screen",
            json={"names": ["Vladimir Putin", "Sberbank of Russia PJSC", "Acme Trading LLC"]},
        )
        assert r.status_code == 200
        d = r.json()
        assert d["summary"]["total_screened"] == 3
        assert d["results"][0]["screening_decision"] == DECISION_BLOCK
        assert d["results"][1]["screening_decision"] == DECISION_BLOCK

        r = client.get("/v1/programs")
        assert r.status_code == 200
        p = r.json()
        codes = {x["program"] for x in p["programs"]}
        assert "RUSSIA-EO14024" in codes
        assert "SDGT" in codes
        assert p["program_count"] >= 50
        assert p["total_entries"] > 15000

        r = client.get("/v1/programs", params={"q": "DPRK"})
        assert r.status_code == 200
        assert any("DPRK" in x["program"] for x in r.json()["programs"])
