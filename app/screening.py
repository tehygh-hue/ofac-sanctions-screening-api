"""OFAC SDN screening engine.

Parses the official OFAC SDN CSV exports (``sdn.csv``, ``alt.csv``,
``sdn_comments.csv``) into an in-memory index and scores a query name against
every SDN entry (primary name + aliases) with a deterministic, auditable fuzzy
matcher:

    match_score = round(100 * (0.5 * token_dice + 0.5 * query_coverage))

  * normalized exact match or exact token-set match -> 100
  * query tokens are an exact subset of the listed name's tokens -> at least 94
  * otherwise: symmetric best-match token Dice + query token coverage
    (token similarity = 1 - levenshtein(a, b) / max(len(a), len(b)); tokens
    below 0.70 similarity are ignored; single-letter initials score 0.60)

Decision bands (``screening_decision``):

    BLOCK_AND_ESCALATE  top match_score >= 85
    MANUAL_REVIEW       top match_score 65-84
    CLEAR               no match with match_score >= 65 (or none >= min_score)

Exact identifier hits — digital currency address (crypto wallet), vessel IMO
number and vessel/aircraft call sign — score 100.
"""

from __future__ import annotations

import csv
import io
import math
import re
import threading
import time
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, Iterable, Sequence

from .sources import (
    ALT_URL,
    COMMENTS_URL,
    SDN_URL,
    SourceClient,
    SourceError,
    cache_ttl_seconds,
)

SCORING_VERSION = "1.0"

# --------------------------------------------------------------------------- #
# Matching constants
# --------------------------------------------------------------------------- #
TOKEN_DICE_WEIGHT = 0.5
QUERY_COVERAGE_WEIGHT = 0.5
TOKEN_MATCH_FLOOR = 0.70
INITIAL_TOKEN_SCORE = 0.60
EXACT_TOKEN_SUBSET_SCORE = 94
SINGLE_TOKEN_SUBSET_MIN_LEN = 5
MAX_SCORE = 100

BLOCK_THRESHOLD = 85
REVIEW_THRESHOLD = 65
DEFAULT_MIN_SCORE = 60
MAX_BATCH_SIZE = 50
MAX_CANDIDATE_ENTRIES = 2000
MAX_CANDIDATE_TOKENS_PER_QUERY_TOKEN = 150

DECISION_BLOCK = "BLOCK_AND_ESCALATE"
DECISION_REVIEW = "MANUAL_REVIEW"
DECISION_CLEAR = "CLEAR"
DECISIONS = [DECISION_BLOCK, DECISION_REVIEW, DECISION_CLEAR]

ENTITY_TYPES = ["individual", "entity", "vessel", "aircraft"]

OFFICIAL_PROFILE_URL = "https://sanctionssearch.ofac.treas.gov/Details.aspx?id={ent_num}"

# Legal-form suffixes that are ignored when comparing names
# ("Sberbank of Russia PJSC" == "SBERBANK OF RUSSIA").
LEGAL_SUFFIXES = frozenset(
    {
        "LLC", "INC", "INCORPORATED", "LTD", "LIMITED", "CORP", "CORPORATION",
        "CO", "COMPANY", "LP", "LLP", "PLC", "SA", "SAS", "SARL", "AG",
        "GMBH", "BV", "NV", "SE", "OOO", "OAO", "ZAO", "PAO", "PJSC", "JSC",
        "OJSC", "CJSC", "PTE", "BHD", "SDN", "SRL", "SPA", "KGAA", "KG",
        "AB", "OY", "OYJ", "AS", "KK", "KFT", "SRO", "DOO",
    }
)

# Connector words ignored during token matching (kept only if nothing else remains).
STOPWORDS = frozenset({"THE", "OF", "AND", "FOR"})

DISCLAIMER = (
    "Screening result derived from the public U.S. Treasury OFAC Specially Designated "
    "Nationals (SDN) list only (sdn.csv / alt.csv / sdn_comments.csv). It is an "
    "informational compliance aid, not legal advice and not a determination of sanctions "
    "liability. Fuzzy matches require human verification against the official OFAC record "
    "(date of birth, nationality, address, identifiers) before any transaction decision. "
    "The SDN list is one of several sanctions lists (BIS Entity List, OFAC non-SDN lists, "
    "UK OFSI, EU consolidated list, etc.) — screen against the others where required. "
    "Independent tool, not affiliated with or endorsed by the U.S. Department of the Treasury."
)

DECISION_GUIDANCE = {
    DECISION_BLOCK: (
        "Strong potential match to the OFAC SDN list. Do not proceed with the transaction; "
        "escalate to a compliance officer, verify the match (DOB, nationality, address, "
        "identifiers) against the official OFAC record, and hold until cleared."
    ),
    DECISION_REVIEW: (
        "Possible fuzzy match to the OFAC SDN list. Route to manual compliance review; "
        "compare identifiers and confirm whether it is a true match or a false positive "
        "before proceeding."
    ),
    DECISION_CLEAR: (
        "No OFAC SDN match at or above the review threshold. This is not a guarantee of "
        "absence of sanctions risk — rescreen after list updates and check other lists "
        "(BIS Entity List, UK OFSI, EU) where required."
    ),
}

# Plain-language labels for the major OFAC program codes (SDN.csv Program column).
PROGRAM_LABELS: dict[str, str] = {
    "RUSSIA-EO14024": "Russia-related sanctions (E.O. 14024)",
    "SDGT": "Specially Designated Global Terrorists (E.O. 13224)",
    "IFSR": "Iranian Financial Sanctions Regulations (31 CFR 560)",
    "SDNTK": "Foreign narcotics kingpins (21 U.S.C. 1901 et seq.)",
    "NPWMD": "Weapons of mass destruction proliferators (E.O. 13382)",
    "IRAN-EO13902": "Iran-related sanctions (E.O. 13902)",
    "ILLICIT-DRUGS-EO14059": "Illicit drug trade sanctions (E.O. 14059)",
    "GLOMAG": "Global Magnitsky human rights sanctions (E.O. 13818)",
    "IRAN": "Iran sanctions (31 CFR 560)",
    "UKRAINE-EO13662": "Ukraine-/Russia-related sanctions (E.O. 13662)",
    "IRAN-EO13846": "Iran-related sanctions (E.O. 13846)",
    "TCO": "Transnational criminal organizations (E.O. 13581)",
    "IRGC": "Islamic Revolutionary Guard Corps-related sanctions",
    "CYBER2": "Significant malicious cyber-enabled activity (E.O. 13694 / 13757)",
    "IRAN-HR": "Iran human rights abuses (E.O. 13553)",
    "UKRAINE-EO13661": "Ukraine-related sanctions (E.O. 13661)",
    "DPRK4": "North Korea sanctions (E.O. 13810)",
    "BELARUS-EO14038": "Belarus-related sanctions (E.O. 14038)",
    "VENEZUELA-EO13850": "Venezuela-related sanctions (E.O. 13850)",
    "PAARSSR-EO13894": "Syria-related sanctions (E.O. 13894)",
    "DPRK3": "North Korea sanctions (E.O. 13722 / 13687)",
    "VENEZUELA": "Venezuela sanctions (31 CFR 591)",
    "BALKANS": "Western Balkans sanctions",
    "UKRAINE-EO13660": "Ukraine-related sanctions (E.O. 13660)",
    "BURMA-EO14014": "Burma-related sanctions (E.O. 14014)",
    "CUBA-EO14404": "Cuba-related sanctions (E.O. 14404)",
    "DPRK2": "North Korea sanctions (E.O. 13687)",
    "IRAN-EO13876": "Iran-related sanctions (E.O. 13876)",
    "IRAQ2": "Iraq-related sanctions (31 CFR 576)",
    "ELECTION-EO13848": "Foreign interference in U.S. elections (E.O. 13848)",
    "CYBER4": "Significant malicious cyber-enabled activity",
    "FTO": "Foreign Terrorist Organizations",
    "UKRAINE-EO13685": "Ukraine-/Russia-related sanctions (E.O. 13685)",
    "DRCONGO": "Democratic Republic of the Congo sanctions",
    "CAATSA - RUSSIA": "Countering America's Adversaries Through Sanctions Act — Russia",
    "NICARAGUA": "Nicaragua sanctions (31 CFR 587)",
    "CUBA": "Cuba sanctions (31 CFR 515)",
    "BELARUS": "Belarus sanctions (31 CFR 548)",
    "DPRK": "North Korea sanctions (31 CFR 510)",
    "VENEZUELA-EO13884": "Venezuela-related sanctions (E.O. 13884)",
    "MAGNIT": "Sergei Magnitsky human rights accountability (E.O. 13661)",
    "IRAN-EO13871": "Iran-related sanctions (E.O. 13871)",
    "SUDAN-EO14098": "Sudan-related sanctions (E.O. 14098)",
    "IRAN-CON-ARMS-EO": "Iran conventional arms sanctions",
    "LIBYA3": "Libya sanctions (E.O. 13726)",
    "IRAN-TRA": "Iran-related terrorism sanctions",
    "SOMALIA": "Somalia sanctions",
    "CAR": "Central African Republic sanctions",
    "PEESA-EO14039": "Protecting Europe's Energy Security Act (Nord Stream 2; E.O. 14039)",
    "IFCA": "Iran Freedom and Counter-Proliferation Act",
    "SDNT": "Foreign narcotics traffickers (31 CFR 536)",
    "SOUTH SUDAN": "South Sudan sanctions",
    "BALKANS-EO14033": "Western Balkans sanctions (E.O. 14033)",
    "CAATSA - IRAN": "Countering America's Adversaries Through Sanctions Act — Iran",
    "HOSTAGES-EO14078": "Wrongful detention and hostage-taking sanctions (E.O. 14078)",
    "LIBYA2": "Libya-related sanctions",
    "ICC-EO14203": "International Criminal Court-related sanctions (E.O. 14203)",
    "HRIT-IR": "Iran human rights abuses",
    "LEBANON": "Lebanon-related sanctions",
    "IRAQ3": "Iraq-related sanctions",
    "YEMEN": "Yemen-related sanctions",
    "CYBER3": "Significant malicious cyber-enabled activity",
    "RUSSIA-EO14065": "Russia-related sanctions (E.O. 14065)",
    "NICARAGUA-NHRAA": "Nicaragua human rights sanctions",
    "DARFUR": "Darfur sanctions",
    "MALI-EO13882": "Mali-related sanctions (E.O. 13882)",
    "DPRK-NKSPEA": "North Korea sanctions (NKSPEA)",
    "HRIT-SY": "Syria human rights abuses",
}

_DC_RE = re.compile(r"Digital Currency Address\s*-\s*([A-Z0-9]+)\s+([A-Za-z0-9]+)")
_IMO_RE = re.compile(r"\bIMO\s*(\d{7})\b")
_PROGRAM_SPLIT_RE = re.compile(r"\]\s*\[")
_NON_ALNUM_RE = re.compile(r"[^A-Z0-9]+")
_WS_RE = re.compile(r"\s+")


class InputError(ValueError):
    """Invalid request input (mapped to HTTP 422)."""


# --------------------------------------------------------------------------- #
# Normalization & tokenization
# --------------------------------------------------------------------------- #
def _has_non_latin_letters(normalized: str) -> bool:
    """True when the normalized text contains letters outside the Latin A-Z range."""
    return any(ch.isalpha() and not ("A" <= ch <= "Z") for ch in normalized)


def normalize_name(value: Any) -> str:
    """Uppercase, strip accents/punctuation, collapse whitespace."""
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.upper()
    cleaned = "".join(ch if ch.isalnum() else " " for ch in text)
    return " ".join(cleaned.split())


def tokenize(value: Any) -> tuple[str, ...]:
    """Normalized tokens with legal-form suffixes (LLC, PJSC, …) removed."""
    norm = normalize_name(value)
    if not norm:
        return ()
    raw = norm.split()
    core = [t for t in raw if t not in LEGAL_SUFFIXES and t not in STOPWORDS]
    if core:
        return tuple(core)
    return tuple(raw)


def _digits_only(value: str) -> str:
    return re.sub(r"[^0-9]", "", value or "")


def _compact_alnum(value: str) -> str:
    return _NON_ALNUM_RE.sub("", str(value or "").upper())


# --------------------------------------------------------------------------- #
# Token similarity
# --------------------------------------------------------------------------- #
def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


@lru_cache(maxsize=250_000)
def token_similarity(a: str, b: str) -> float:
    """Similarity of two normalized tokens in [0, 1]; below the floor -> 0.0."""
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    la, lb = len(a), len(b)
    if la == 1 or lb == 1:
        short, long_ = (a, b) if la <= lb else (b, a)
        if len(short) == 1 and long_[0] == short:
            return INITIAL_TOKEN_SCORE
        return 0.0
    max_len = max(la, lb)
    if max_len - min(la, lb) > max_len * (1.0 - TOKEN_MATCH_FLOOR):
        return 0.0
    ratio = 1.0 - _levenshtein(a, b) / max_len
    return ratio if ratio >= TOKEN_MATCH_FLOOR else 0.0


def _trigrams(token: str) -> tuple[str, ...]:
    padded = f"^{token}$"
    return tuple(padded[i : i + 3] for i in range(len(padded) - 2))


def _score_tokens(q_tokens: Sequence[str], c_tokens: Sequence[str]) -> dict[str, Any]:
    """Greedy unique best-match between query tokens and listed tokens."""
    nq, nc = len(q_tokens), len(c_tokens)
    pairs: list[tuple[float, int, int]] = []
    for qi, qt in enumerate(q_tokens):
        for ci, ct in enumerate(c_tokens):
            sim = token_similarity(qt, ct)
            # A single-letter token on the *listed* side is too weak to match a longer
            # query token (e.g. "ACME" must not match "A WEE TRADING" via the letter A).
            if sim == INITIAL_TOKEN_SCORE and len(ct) == 1 and len(qt) > 1:
                sim = 0.0
            if sim > 0.0:
                pairs.append((sim, qi, ci))
    pairs.sort(key=lambda x: (-x[0], x[1], x[2]))
    q_best = [0.0] * nq
    c_best = [0.0] * nc
    matched: list[dict[str, Any]] = []
    for sim, qi, ci in pairs:
        if q_best[qi] > 0.0 or c_best[ci] > 0.0:
            continue
        q_best[qi] = sim
        c_best[ci] = sim
        matched.append(
            {
                "query_token": q_tokens[qi],
                "list_token": c_tokens[ci],
                "similarity": round(sim, 4),
            }
        )
    matched.sort(key=lambda m: (-m["similarity"], m["query_token"]))
    s_q = sum(q_best)
    s_c = sum(c_best)
    dice = (s_q + s_c) / (nq + nc)
    coverage = s_q / nq
    return {
        "token_dice": round(dice, 4),
        "query_coverage": round(coverage, 4),
        "matched_tokens": matched,
        "exact_subset": all(v >= 1.0 for v in q_best),
    }


def score_name_pair(
    query_norm: str,
    query_tokens: Sequence[str],
    candidate_norm: str,
    candidate_tokens: Sequence[str],
) -> tuple[int, dict[str, Any]]:
    """Score one query name against one candidate name (0-100)."""
    base_breakdown: dict[str, Any] = {
        "formula": "round(100 * (0.5 * token_dice + 0.5 * query_coverage))",
        "token_dice": 0.0,
        "query_coverage": 0.0,
        "matched_tokens": [],
    }
    if not query_tokens or not candidate_tokens:
        return 0, {**base_breakdown, "method": "no_tokens", "score_before_floor": 0.0}

    if query_norm == candidate_norm:
        return 100, {**base_breakdown, "method": "exact_normalized", "score_before_floor": 100.0}

    if sorted(query_tokens) == sorted(candidate_tokens):
        return 100, {**base_breakdown, "method": "exact_token_set", "score_before_floor": 100.0}

    m = _score_tokens(query_tokens, candidate_tokens)
    raw = 100.0 * (
        TOKEN_DICE_WEIGHT * m["token_dice"] + QUERY_COVERAGE_WEIGHT * m["query_coverage"]
    )
    method = "fuzzy_token_weighted"
    if m["exact_subset"] and (
        len(query_tokens) >= 2
        or (len(query_tokens) == 1 and len(query_tokens[0]) >= SINGLE_TOKEN_SUBSET_MIN_LEN)
    ):
        method = "exact_token_subset"
        raw = max(raw, float(EXACT_TOKEN_SUBSET_SCORE))

    score = int(min(MAX_SCORE, round(raw + 1e-9)))
    return score, {
        "formula": base_breakdown["formula"],
        "method": method,
        "token_dice": m["token_dice"],
        "query_coverage": m["query_coverage"],
        "matched_tokens": m["matched_tokens"],
        "score_before_floor": round(raw, 2),
    }


def decision_for_score(top_score: int | None) -> str:
    value = int(top_score or 0)
    if value >= BLOCK_THRESHOLD:
        return DECISION_BLOCK
    if value >= REVIEW_THRESHOLD:
        return DECISION_REVIEW
    return DECISION_CLEAR


def screening_model() -> dict[str, Any]:
    return {
        "scoring_version": SCORING_VERSION,
        "match_score_formula": (
            "round(100 * (0.5 * token_dice + 0.5 * query_coverage)); "
            "exact normalized name or exact token-set match -> 100; "
            "query tokens are an exact subset of the listed name -> at least 94"
        ),
        "token_similarity": (
            "1 - levenshtein(a,b)/max(len(a),len(b)); tokens below 0.70 are ignored; "
            "single-letter initials score 0.60"
        ),
        "token_dice": (
            "(sum of best token similarities for query tokens + sum for listed tokens) / "
            "(query token count + listed token count)"
        ),
        "query_coverage": "sum of best token similarities for query tokens / query token count",
        "decision_thresholds": {
            DECISION_BLOCK: f"top match_score >= {BLOCK_THRESHOLD}",
            DECISION_REVIEW: f"top match_score {REVIEW_THRESHOLD}-{BLOCK_THRESHOLD - 1}",
            DECISION_CLEAR: f"no match with match_score >= {REVIEW_THRESHOLD} (or none >= min_score)",
        },
        "default_min_score": DEFAULT_MIN_SCORE,
        "max_batch_size": MAX_BATCH_SIZE,
        "max_candidates_scored": MAX_CANDIDATE_ENTRIES,
        "legal_suffixes_stripped": sorted(LEGAL_SUFFIXES),
        "stopwords_ignored": sorted(STOPWORDS),
        "identifier_exact_matches": ["digital_currency_address", "imo_number", "call_sign"],
        "normalization": "uppercase, accents stripped, punctuation -> space, whitespace collapsed",
    }


# --------------------------------------------------------------------------- #
# Parsed OFAC list model
# --------------------------------------------------------------------------- #
@dataclass(slots=True)
class Alias:
    alt_num: str
    alt_type: str
    name: str
    norm: str
    tokens: tuple[str, ...]


@dataclass(slots=True)
class SdnEntry:
    ent_num: str
    name: str
    sdn_type: str
    programs: list[str]
    title: str | None
    call_sign: str | None
    vessel_type: str | None
    tonnage: str | None
    grt: str | None
    vessel_flag: str | None
    vessel_owner: str | None
    remarks: str
    imo_number: str | None
    digital_currency_addresses: list[dict[str, str]] = field(default_factory=list)
    aliases: list[Alias] = field(default_factory=list)
    norm: str = ""
    tokens: tuple[str, ...] = ()
    official_profile_url: str = ""


class SdnIndex:
    """In-memory index over the parsed OFAC SDN list."""

    def __init__(
        self,
        entries: list[SdnEntry],
        token_postings: dict[str, list[int]],
        trigram_to_tokens: dict[str, list[str]],
        address_index: dict[str, list[int]],
        imo_index: dict[str, list[int]],
        callsign_index: dict[str, list[int]],
        program_counts: dict[str, int],
        meta: dict[str, Any],
    ) -> None:
        self.entries = entries
        self.token_postings = token_postings
        self.trigram_to_tokens = trigram_to_tokens
        self.address_index = address_index
        self.imo_index = imo_index
        self.callsign_index = callsign_index
        self.program_counts = program_counts
        self.meta = meta

    def program_list(self) -> list[dict[str, Any]]:
        rows = []
        for code, count in self.program_counts.items():
            rows.append(
                {
                    "program": code,
                    "family": code.split(" - ")[0].split("-")[0],
                    "entry_count": count,
                    "label": PROGRAM_LABELS.get(code),
                }
            )
        rows.sort(key=lambda r: (-r["entry_count"], r["program"]))
        return rows

    def list_meta(self, cache_state: dict[str, Any] | None = None) -> dict[str, Any]:
        meta = dict(self.meta)
        if cache_state:
            meta.update(cache_state)
        return meta


# --------------------------------------------------------------------------- #
# CSV parsing
# --------------------------------------------------------------------------- #
def _clean(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text or text == "-0-":
        return None
    return text


def _split_programs(value: Any) -> list[str]:
    field_text = str(value or "").strip()
    if not field_text or field_text == "-0-":
        return []
    parts = []
    for chunk in _PROGRAM_SPLIT_RE.split(field_text):
        code = chunk.strip(" []").strip()
        if code and code != "-0-" and code not in parts:
            parts.append(code)
    return parts


def parse_sdn_csv(text: str) -> list[dict[str, Any]]:
    """Parse sdn.csv (no header, 12 columns; ``-0-`` means blank)."""
    rows: list[dict[str, Any]] = []
    reader = csv.reader(io.StringIO(text))
    for raw in reader:
        if len(raw) < 12:
            continue
        ent_num = str(raw[0]).strip()
        name = str(raw[1]).strip()
        if not ent_num or not name:
            continue
        sdn_type = _clean(raw[2]) or "entity"
        rows.append(
            {
                "ent_num": ent_num,
                "name": name,
                "sdn_type": sdn_type,
                "programs": _split_programs(raw[3]),
                "title": _clean(raw[4]),
                "call_sign": _clean(raw[5]),
                "vessel_type": _clean(raw[6]),
                "tonnage": _clean(raw[7]),
                "grt": _clean(raw[8]),
                "vessel_flag": _clean(raw[9]),
                "vessel_owner": _clean(raw[10]),
                "remarks": str(raw[11]).strip() if raw[11].strip() != "-0-" else "",
            }
        )
    return rows


def parse_alt_csv(text: str) -> dict[str, list[dict[str, str]]]:
    """Parse alt.csv: ent_num, alt_num, alt_type (aka/fka/nka), alt_name, alt_remarks."""
    out: dict[str, list[dict[str, str]]] = defaultdict(list)
    reader = csv.reader(io.StringIO(text))
    for raw in reader:
        if len(raw) < 4:
            continue
        ent_num = str(raw[0]).strip()
        name = str(raw[3]).strip()
        if not ent_num or not name:
            continue
        alt_type = str(raw[2]).strip().lower() or "aka"
        out[ent_num].append(
            {
                "alt_num": str(raw[1]).strip(),
                "alt_type": alt_type,
                "name": name,
            }
        )
    return dict(out)


def parse_comments_csv(text: str) -> dict[str, str]:
    """Parse sdn_comments.csv: ent_num, remarks continuation."""
    out: dict[str, str] = {}
    reader = csv.reader(io.StringIO(text))
    for raw in reader:
        if len(raw) < 2:
            continue
        ent_num = str(raw[0]).strip()
        extra = str(raw[1]).strip()
        if ent_num and extra:
            out[ent_num] = extra
    return out


def _extract_digital_currency(remarks: str) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for match in _DC_RE.finditer(remarks or ""):
        currency = match.group(1).strip().upper()
        address = match.group(2).strip()
        key = (currency, address)
        if key in seen:
            continue
        seen.add(key)
        found.append({"currency": currency, "address": address})
    return found


def _extract_imo(remarks: str) -> str | None:
    match = _IMO_RE.search(remarks or "")
    return match.group(1) if match else None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


# --------------------------------------------------------------------------- #
# Index building
# --------------------------------------------------------------------------- #
def build_index(
    sc: SourceClient,
    *,
    sdn_url: str = SDN_URL,
    alt_url: str = ALT_URL,
    comments_url: str = COMMENTS_URL,
) -> SdnIndex:
    """Fetch the OFAC exports and build the in-memory screening index."""
    fetched_at = _utc_now()
    sources_failed: list[str] = []
    files: list[dict[str, Any]] = []

    sdn_file = sc.fetch_file(sdn_url)  # required — SourceError -> HTTP 503
    files.append(
        {
            "name": "sdn.csv",
            "url": sdn_url,
            "bytes": sdn_file["bytes"],
            "last_modified": sdn_file.get("last_modified"),
            "fetched_at": sdn_file["fetched_at"],
        }
    )
    sdn_rows = parse_sdn_csv(sdn_file["text"])
    if not sdn_rows:
        raise SourceError("OFAC sdn.csv returned no parseable rows.")

    alt_rows: dict[str, list[dict[str, str]]] = {}
    try:
        alt_file = sc.fetch_file(alt_url)
        files.append(
            {
                "name": "alt.csv",
                "url": alt_url,
                "bytes": alt_file["bytes"],
                "last_modified": alt_file.get("last_modified"),
                "fetched_at": alt_file["fetched_at"],
            }
        )
        alt_rows = parse_alt_csv(alt_file["text"])
    except SourceError as exc:
        sources_failed.append(f"alt.csv: {exc}")

    comments_rows: dict[str, str] = {}
    try:
        comments_file = sc.fetch_file(comments_url)
        files.append(
            {
                "name": "sdn_comments.csv",
                "url": comments_url,
                "bytes": comments_file["bytes"],
                "last_modified": comments_file.get("last_modified"),
                "fetched_at": comments_file["fetched_at"],
            }
        )
        comments_rows = parse_comments_csv(comments_file["text"])
    except SourceError as exc:
        sources_failed.append(f"sdn_comments.csv: {exc}")

    entries: list[SdnEntry] = []
    token_postings: dict[str, list[int]] = defaultdict(list)
    address_index: dict[str, list[int]] = defaultdict(list)
    imo_index: dict[str, list[int]] = defaultdict(list)
    callsign_index: dict[str, list[int]] = defaultdict(list)
    program_counts: dict[str, int] = defaultdict(int)
    unique_tokens: set[str] = set()
    alias_count = 0

    for row in sdn_rows:
        ent_num = row["ent_num"]
        remarks = row["remarks"]
        extra = comments_rows.get(ent_num)
        if extra and extra not in remarks:
            remarks = f"{remarks} {extra}".strip() if remarks else extra

        aliases: list[Alias] = []
        for a in alt_rows.get(ent_num, []):
            norm = normalize_name(a["name"])
            tokens = tokenize(a["name"])
            if tokens:
                aliases.append(
                    Alias(
                        alt_num=a["alt_num"],
                        alt_type=a["alt_type"],
                        name=a["name"],
                        norm=norm,
                        tokens=tokens,
                    )
                )

        norm = normalize_name(row["name"])
        tokens = tokenize(row["name"])
        dc_addresses = _extract_digital_currency(remarks)
        imo = _extract_imo(remarks)
        entry = SdnEntry(
            ent_num=ent_num,
            name=row["name"],
            sdn_type=row["sdn_type"],
            programs=row["programs"],
            title=row["title"],
            call_sign=row["call_sign"],
            vessel_type=row["vessel_type"],
            tonnage=row["tonnage"],
            grt=row["grt"],
            vessel_flag=row["vessel_flag"],
            vessel_owner=row["vessel_owner"],
            remarks=remarks,
            imo_number=imo,
            digital_currency_addresses=dc_addresses,
            aliases=aliases,
            norm=norm,
            tokens=tokens,
            official_profile_url=OFFICIAL_PROFILE_URL.format(ent_num=ent_num),
        )
        idx = len(entries)
        entries.append(entry)
        alias_count += len(aliases)

        for code in entry.programs:
            program_counts[code] += 1

        for tok in tokens:
            if len(tok) >= 2:
                token_postings[tok].append(idx)
                unique_tokens.add(tok)
        for alias in aliases:
            for tok in alias.tokens:
                if len(tok) >= 2:
                    token_postings[tok].append(idx)
                    unique_tokens.add(tok)

        for dc in dc_addresses:
            key = _compact_alnum(dc["address"])
            if key:
                address_index[key].append(idx)
        if imo:
            imo_index[imo].append(idx)
        if row["call_sign"]:
            key = _compact_alnum(row["call_sign"])
            if key:
                callsign_index[key].append(idx)

    # Dedupe posting lists (an entry can contain the same token in name + alias).
    for tok, plist in list(token_postings.items()):
        if len(plist) > 1:
            seen: set[int] = set()
            deduped: list[int] = []
            for e in plist:
                if e not in seen:
                    seen.add(e)
                    deduped.append(e)
            token_postings[tok] = deduped

    trigram_to_tokens: dict[str, list[str]] = defaultdict(list)
    for tok in unique_tokens:
        for tg in _trigrams(tok):
            trigram_to_tokens[tg].append(tok)

    last_modified = sdn_file.get("last_modified")
    published_date = None
    if last_modified:
        try:
            from email.utils import parsedate_to_datetime

            published_date = parsedate_to_datetime(last_modified).date().isoformat()
        except (TypeError, ValueError):
            published_date = None

    meta = {
        "source": "U.S. Treasury OFAC Specially Designated Nationals (SDN) List",
        "source_url": sdn_url,
        "files": files,
        "last_modified": last_modified,
        "published_date": published_date,
        "fetched_at": fetched_at,
        "index_built_at": _utc_now(),
        "entry_count": len(entries),
        "alias_count": alias_count,
        "program_count": len(program_counts),
        "digital_currency_address_count": sum(len(e.digital_currency_addresses) for e in entries),
        "type_counts": {
            t: sum(1 for e in entries if e.sdn_type == t)
            for t in ("individual", "entity", "vessel", "aircraft")
        },
        "partial": bool(sources_failed),
        "sources_failed": sources_failed,
    }

    return SdnIndex(
        entries=entries,
        token_postings=dict(token_postings),
        trigram_to_tokens=dict(trigram_to_tokens),
        address_index=dict(address_index),
        imo_index=dict(imo_index),
        callsign_index=dict(callsign_index),
        program_counts=dict(program_counts),
        meta=meta,
    )


# --------------------------------------------------------------------------- #
# Index cache (TTL, thread-safe)
# --------------------------------------------------------------------------- #
_INDEX_LOCK = threading.Lock()
_INDEX_STATE: dict[str, Any] = {}


def clear_index() -> None:
    with _INDEX_LOCK:
        _INDEX_STATE.clear()
        token_similarity.cache_clear()


def get_index(sc: SourceClient) -> tuple[SdnIndex, dict[str, Any]]:
    """Return the cached SDN index (rebuilding after the TTL), plus cache state."""
    ttl = cache_ttl_seconds()
    now = time.monotonic()
    with _INDEX_LOCK:
        index = _INDEX_STATE.get("index")
        if index is not None and now < _INDEX_STATE.get("expires_at", 0.0):
            state = {
                "cache_age_seconds": round(now - _INDEX_STATE.get("built_monotonic", now), 1),
                "cache_ttl_seconds": ttl,
                "cache_expires_in_seconds": round(_INDEX_STATE.get("expires_at", now) - now, 1),
            }
            return index, state
        index = build_index(sc)
        built = time.monotonic()
        _INDEX_STATE["index"] = index
        _INDEX_STATE["built_monotonic"] = built
        _INDEX_STATE["expires_at"] = built + ttl if ttl > 0 else built
        state = {
            "cache_age_seconds": 0.0,
            "cache_ttl_seconds": ttl,
            "cache_expires_in_seconds": ttl if ttl > 0 else 0.0,
        }
        return index, state


# --------------------------------------------------------------------------- #
# Candidate generation
# --------------------------------------------------------------------------- #
def _candidate_entries(
    index: SdnIndex, q_tokens: Sequence[str], limit: int = MAX_CANDIDATE_ENTRIES
) -> tuple[list[int], bool]:
    postings = index.token_postings
    trigram_map = index.trigram_to_tokens

    per_query_best: list[dict[int, float]] = []
    for qt in q_tokens:
        if len(qt) < 2:
            per_query_best.append({})
            continue
        cand_tokens: set[str] = set()
        if qt in postings:
            cand_tokens.add(qt)
        if len(qt) >= 3:
            for tg in _trigrams(qt):
                toks = trigram_map.get(tg)
                if toks:
                    cand_tokens.update(toks)
                if len(cand_tokens) > 4000:
                    break
        scored: list[tuple[float, str]] = []
        for ct in cand_tokens:
            sim = token_similarity(qt, ct)
            if sim > 0.0:
                scored.append((sim, ct))
        scored.sort(key=lambda x: (-x[0], x[1]))
        scored = scored[:MAX_CANDIDATE_TOKENS_PER_QUERY_TOKEN]
        ebest: dict[int, float] = {}
        for sim, ct in scored:
            plist = postings.get(ct)
            if not plist:
                continue
            for e in plist:
                if sim > ebest.get(e, 0.0):
                    ebest[e] = sim
        per_query_best.append(ebest)

    entry_score: dict[int, float] = {}
    for ebest in per_query_best:
        for e, s in ebest.items():
            entry_score[e] = entry_score.get(e, 0.0) + s
    if not entry_score:
        return [], False
    ranked = sorted(entry_score.items(), key=lambda kv: (-kv[1], kv[0]))
    truncated = len(ranked) > limit
    return [e for e, _ in ranked[:limit]], truncated


def _identifier_hits(index: SdnIndex, query_raw: str) -> list[dict[str, Any]]:
    """Exact identifier hits: crypto address, vessel IMO number, call sign."""
    hits: list[dict[str, Any]] = []
    compact = _compact_alnum(query_raw)
    if not compact:
        return hits
    if compact in index.address_index:
        for e in index.address_index[compact]:
            entry = index.entries[e]
            original = next(
                (
                    dc["address"]
                    for dc in entry.digital_currency_addresses
                    if _compact_alnum(dc["address"]) == compact
                ),
                compact,
            )
            hits.append(
                {
                    "entry_idx": e,
                    "match_type": "digital_currency_address",
                    "matched_name": original,
                    "score_breakdown": {
                        "method": "digital_currency_address_exact",
                        "matched_identifier": original,
                    },
                }
            )
    if len(compact) == 7 and compact.isdigit() and compact in index.imo_index:
        for e in index.imo_index[compact]:
            hits.append(
                {
                    "entry_idx": e,
                    "match_type": "imo_number",
                    "matched_name": compact,
                    "score_breakdown": {
                        "method": "imo_number_exact",
                        "matched_identifier": compact,
                    },
                }
            )
    if compact in index.callsign_index:
        for e in index.callsign_index[compact]:
            entry = index.entries[e]
            hits.append(
                {
                    "entry_idx": e,
                    "match_type": "call_sign",
                    "matched_name": entry.call_sign or compact,
                    "score_breakdown": {
                        "method": "call_sign_exact",
                        "matched_identifier": entry.call_sign or compact,
                    },
                }
            )
    return hits


def _program_matches(entry_programs: Sequence[str], wanted: str) -> bool:
    w = wanted.strip().upper()
    if not w:
        return True
    for p in entry_programs:
        pu = p.upper()
        if pu == w or pu.startswith(w):
            return True
    return False


def _program_filter_is_known(index: SdnIndex, wanted: str) -> bool:
    w = wanted.strip().upper()
    if not w:
        return True
    return any(
        code.upper() == w or code.upper().startswith(w) for code in index.program_counts
    )


def _alias_names_sample(entry: SdnEntry, limit: int = 10) -> list[str]:
    return [a.name for a in entry.aliases[:limit]]


def _build_match(
    entry: SdnEntry,
    *,
    score: int,
    match_type: str,
    matched_name: str,
    matched_alias: bool,
    alias_type: str | None,
    score_breakdown: dict[str, Any],
) -> dict[str, Any]:
    return {
        "ent_num": entry.ent_num,
        "sdn_name": entry.name,
        "sdn_type": entry.sdn_type,
        "programs": list(entry.programs),
        "title": entry.title,
        "match_score": int(score),
        "match_type": match_type,
        "matched_name": matched_name,
        "matched_alias": bool(matched_alias),
        "alias_type": alias_type,
        "score_breakdown": score_breakdown,
        "call_sign": entry.call_sign,
        "vessel_type": entry.vessel_type,
        "vessel_flag": entry.vessel_flag,
        "vessel_owner": entry.vessel_owner,
        "imo_number": entry.imo_number,
        "digital_currency_addresses": list(entry.digital_currency_addresses),
        "alias_count": len(entry.aliases),
        "aliases_sample": _alias_names_sample(entry),
        "remarks": entry.remarks,
        "official_profile_url": entry.official_profile_url,
    }


def _score_entry(
    query_norm: str,
    query_tokens: Sequence[str],
    entry: SdnEntry,
    *,
    include_aliases: bool,
) -> dict[str, Any] | None:
    """Return the best match record for this entry (primary name + aliases)."""
    best_score, best_bd = score_name_pair(query_norm, query_tokens, entry.norm, entry.tokens)
    best_name = entry.name
    best_alias = False
    best_alias_type: str | None = None

    if include_aliases and entry.aliases:
        for alias in entry.aliases:
            score, bd = score_name_pair(query_norm, query_tokens, alias.norm, alias.tokens)
            if score > best_score:
                best_score, best_bd = score, bd
                best_name = alias.name
                best_alias = True
                best_alias_type = alias.alt_type

    if best_score <= 0:
        return None
    return _build_match(
        entry,
        score=best_score,
        match_type=best_bd.get("method", "fuzzy_token_weighted"),
        matched_name=best_name,
        matched_alias=best_alias,
        alias_type=best_alias_type,
        score_breakdown=best_bd,
    )


# --------------------------------------------------------------------------- #
# Core screening
# --------------------------------------------------------------------------- #
def _screen_one(
    index: SdnIndex,
    *,
    name: str,
    entity_type: str | None,
    program: str | None,
    min_score: int,
    limit: int,
    include_aliases: bool,
) -> dict[str, Any]:
    query_norm = normalize_name(name)
    query_tokens = tokenize(name)
    if not query_tokens:
        raise InputError("`name` must contain at least one letter or digit.")

    if program and not _program_filter_is_known(index, program):
        raise InputError(
            f"Unknown OFAC program filter `{program}`. Call GET /v1/programs for the "
            "exact program codes (e.g. `RUSSIA-EO14024`, `SDGT`, `DPRK`, `IRAN`)."
        )

    entity_filter = (entity_type or "").strip().lower() or None
    if entity_filter and entity_filter not in ENTITY_TYPES:
        raise InputError(
            "`entity_type` must be one of: individual, entity, vessel, aircraft."
        )

    program_filter = (program or "").strip().upper() or None

    # Non-Latin script queries (e.g. Cyrillic "Владимир Путин") cannot be fuzzy-matched
    # against the Latin transliterations stored in the SDN file. Returning CLEAR here
    # would be a dangerous false negative, so route them to manual review instead.
    if _has_non_latin_letters(query_norm):
        rationale = [
            "The query contains non-Latin script characters (for example Cyrillic). "
            "The OFAC SDN matcher compares Latin-script names, so a CLEAR result would be "
            "unsafe. Route this name to MANUAL_REVIEW and screen the Latin transliteration "
            "(for example 'Vladimir Putin' for 'Владимир Путин')."
        ]
        return {
            "name": name,
            "query": {
                "name": name,
                "normalized_name": query_norm,
                "query_tokens": list(query_tokens),
                "entity_type": entity_filter,
                "program": program_filter,
                "min_score": min_score,
                "limit": limit,
                "include_aliases": include_aliases,
            },
            "screening_decision": DECISION_REVIEW,
            "decision_guidance": DECISION_GUIDANCE[DECISION_REVIEW],
            "decision_rationale": rationale,
            "top_match_score": 0,
            "match_count": 0,
            "matches_returned": 0,
            "matches_truncated": False,
            "matches": [],
            "evidence": {
                "candidates_scored": 0,
                "candidates_truncated": False,
                "identifier_hits": 0,
                "program_filter": program_filter,
                "entity_type_filter": entity_filter,
                "non_latin_query": True,
            },
        }

    cand_indices, candidates_truncated = _candidate_entries(index, query_tokens)
    candidates_scored = 0
    by_ent: dict[str, dict[str, Any]] = {}

    for e_idx in cand_indices:
        entry = index.entries[e_idx]
        if entity_filter and entry.sdn_type != entity_filter:
            continue
        if program_filter and not _program_matches(entry.programs, program_filter):
            continue
        candidates_scored += 1
        record = _score_entry(
            query_norm, query_tokens, entry, include_aliases=include_aliases
        )
        if record is None or record["match_score"] < min_score:
            continue
        prev = by_ent.get(entry.ent_num)
        if prev is None or record["match_score"] > prev["match_score"]:
            by_ent[entry.ent_num] = record

    identifier_hits_count = 0
    for hit in _identifier_hits(index, name):
        entry = index.entries[hit["entry_idx"]]
        if entity_filter and entry.sdn_type != entity_filter:
            continue
        if program_filter and not _program_matches(entry.programs, program_filter):
            continue
        identifier_hits_count += 1
        record = _build_match(
            entry,
            score=100,
            match_type=hit["match_type"],
            matched_name=hit["matched_name"],
            matched_alias=False,
            alias_type=None,
            score_breakdown=hit["score_breakdown"],
        )
        if record["match_score"] < min_score:
            continue
        prev = by_ent.get(entry.ent_num)
        if prev is None or record["match_score"] > prev["match_score"]:
            by_ent[entry.ent_num] = record

    matched_all = sorted(
        by_ent.values(), key=lambda m: (-m["match_score"], m["ent_num"])
    )
    total_matches = len(matched_all)
    matches = matched_all[:limit]
    top_score = matches[0]["match_score"] if matches else 0
    decision = decision_for_score(top_score) if matches else DECISION_CLEAR

    rationale: list[str] = []
    if not matches:
        rationale.append(
            f"No OFAC SDN entry reached the `min_score` floor ({min_score}) for this query"
            + (f" (entity_type={entity_filter})" if entity_filter else "")
            + (f" (program={program_filter})" if program_filter else "")
            + "."
        )
    else:
        top = matches[0]
        rationale.append(
            f"Top match '{top['sdn_name']}' (ent_num {top['ent_num']}) scored "
            f"{top['match_score']}/100 via {top['match_type']}"
            + (f" on alias '{top['matched_name']}'" if top["matched_alias"] else "")
            + f"; programs: {', '.join(top['programs']) or '—'}."
        )
        if len(matches) > 1:
            rationale.append(
                f"{total_matches} OFAC SDN entr(y/ies) scored at or above {min_score}; "
                f"returning top {len(matches)}."
            )
        rationale.append(
            f"Decision rule: >= {BLOCK_THRESHOLD} → {DECISION_BLOCK}; "
            f"{REVIEW_THRESHOLD}-{BLOCK_THRESHOLD - 1} → {DECISION_REVIEW}; "
            f"below {REVIEW_THRESHOLD} → {DECISION_CLEAR}."
        )

    return {
        "name": name,
        "query": {
            "name": name,
            "normalized_name": query_norm,
            "query_tokens": list(query_tokens),
            "entity_type": entity_filter,
            "program": program_filter,
            "min_score": min_score,
            "limit": limit,
            "include_aliases": include_aliases,
        },
        "screening_decision": decision,
        "decision_guidance": DECISION_GUIDANCE[decision],
        "decision_rationale": rationale,
        "top_match_score": top_score,
        "match_count": total_matches,
        "matches_returned": len(matches),
        "matches_truncated": total_matches > len(matches),
        "matches": matches,
        "evidence": {
            "candidates_scored": candidates_scored,
            "candidates_truncated": candidates_truncated,
            "identifier_hits": identifier_hits_count,
            "program_filter": program_filter,
            "entity_type_filter": entity_filter,
        },
    }


def _validate_common(
    *, entity_type: str | None, program: str | None, min_score: int, limit: int
) -> None:
    if entity_type is not None and str(entity_type).strip():
        if str(entity_type).strip().lower() not in ENTITY_TYPES:
            raise InputError(
                "`entity_type` must be one of: individual, entity, vessel, aircraft."
            )
    if not (0 <= int(min_score) <= 100):
        raise InputError("`min_score` must be between 0 and 100.")
    if int(limit) < 1:
        raise InputError("`limit` must be >= 1.")


def screen_core(
    sc: SourceClient,
    *,
    name: str,
    entity_type: str | None = None,
    program: str | None = None,
    min_score: int = DEFAULT_MIN_SCORE,
    limit: int = 5,
    include_aliases: bool = True,
) -> dict[str, Any]:
    if name is None or not str(name).strip():
        raise InputError("`name` is required.")
    _validate_common(
        entity_type=entity_type, program=program, min_score=min_score, limit=limit
    )
    index, cache_state = get_index(sc)
    result = _screen_one(
        index,
        name=str(name).strip(),
        entity_type=entity_type,
        program=program,
        min_score=int(min_score),
        limit=int(limit),
        include_aliases=bool(include_aliases),
    )
    list_meta = index.list_meta(cache_state)
    return {
        "query": result["query"],
        "screening_decision": result["screening_decision"],
        "decision_guidance": result["decision_guidance"],
        "decision_rationale": result["decision_rationale"],
        "top_match_score": result["top_match_score"],
        "match_count": result["match_count"],
        "matches_returned": result["matches_returned"],
        "matches_truncated": result["matches_truncated"],
        "matches": result["matches"],
        "list_meta": list_meta,
        "screening_model": screening_model(),
        "evidence": {
            **result["evidence"],
            "sources_checked": [f["name"] for f in list_meta.get("files", [])],
            "sources_failed": list_meta.get("sources_failed", []),
            "file_requests": getattr(sc, "file_requests", 0),
        },
        "disclaimer": DISCLAIMER,
    }


def batch_screen_core(
    sc: SourceClient,
    *,
    names: Iterable[str],
    entity_type: str | None = None,
    program: str | None = None,
    min_score: int = DEFAULT_MIN_SCORE,
    limit: int = 3,
    include_aliases: bool = True,
) -> dict[str, Any]:
    cleaned: list[str] = []
    for raw in names:
        text = str(raw).strip() if raw is not None else ""
        if not text:
            raise InputError("`names` must not contain empty strings.")
        cleaned.append(text)
    if not cleaned:
        raise InputError("`names` must contain at least one name.")
    if len(cleaned) > MAX_BATCH_SIZE:
        raise InputError(f"`names` can contain at most {MAX_BATCH_SIZE} entries per batch (got {len(cleaned)}).")
    _validate_common(
        entity_type=entity_type, program=program, min_score=min_score, limit=limit
    )
    if int(limit) > 25:
        raise InputError("`limit` must be <= 25 for batch screening.")

    index, cache_state = get_index(sc)
    results: list[dict[str, Any]] = []
    counts = {DECISION_BLOCK: 0, DECISION_REVIEW: 0, DECISION_CLEAR: 0}
    max_score = 0
    total_matches = 0
    total_candidates = 0
    any_truncated = False

    for name in cleaned:
        one = _screen_one(
            index,
            name=name,
            entity_type=entity_type,
            program=program,
            min_score=int(min_score),
            limit=int(limit),
            include_aliases=bool(include_aliases),
        )
        counts[one["screening_decision"]] += 1
        max_score = max(max_score, one["top_match_score"])
        total_matches += one["match_count"]
        total_candidates += one["evidence"]["candidates_scored"]
        any_truncated = any_truncated or one["evidence"]["candidates_truncated"]
        results.append(
            {
                "name": name,
                "screening_decision": one["screening_decision"],
                "decision_guidance": one["decision_guidance"],
                "decision_rationale": one["decision_rationale"],
                "top_match_score": one["top_match_score"],
                "match_count": one["match_count"],
                "matches_returned": one["matches_returned"],
                "matches_truncated": one["matches_truncated"],
                "matches": one["matches"],
            }
        )

    list_meta = index.list_meta(cache_state)
    return {
        "query": {
            "count": len(cleaned),
            "entity_type": (entity_type or "").strip().lower() or None,
            "program": (program or "").strip().upper() or None,
            "min_score": int(min_score),
            "limit": int(limit),
            "include_aliases": bool(include_aliases),
        },
        "summary": {
            "total_screened": len(results),
            "block_and_escalate": counts[DECISION_BLOCK],
            "manual_review": counts[DECISION_REVIEW],
            "clear": counts[DECISION_CLEAR],
            "with_matches": sum(1 for r in results if r["match_count"] > 0),
            "max_match_score": max_score,
            "matches_total": total_matches,
            "screened_at": _utc_now(),
        },
        "results": results,
        "list_meta": list_meta,
        "screening_model": screening_model(),
        "evidence": {
            "candidates_scored": total_candidates,
            "any_candidates_truncated": any_truncated,
            "sources_checked": [f["name"] for f in list_meta.get("files", [])],
            "sources_failed": list_meta.get("sources_failed", []),
            "file_requests": getattr(sc, "file_requests", 0),
        },
        "disclaimer": DISCLAIMER,
    }


def programs_core(sc: SourceClient, *, q: str | None = None) -> dict[str, Any]:
    index, cache_state = get_index(sc)
    rows = index.program_list()
    query = (q or "").strip()
    if query:
        needle = query.upper()
        rows = [
            r
            for r in rows
            if needle in r["program"].upper() or (r["label"] and needle in r["label"].upper())
        ]
    list_meta = index.list_meta(cache_state)
    return {
        "query": {"q": query or None},
        "program_count": index.meta.get("program_count", len(index.program_counts)),
        "programs_returned": len(rows),
        "total_entries": index.meta.get("entry_count", len(index.entries)),
        "programs": rows,
        "list_meta": list_meta,
        "evidence": {
            "sources_checked": [f["name"] for f in list_meta.get("files", [])],
            "sources_failed": list_meta.get("sources_failed", []),
            "file_requests": getattr(sc, "file_requests", 0),
        },
        "disclaimer": DISCLAIMER,
    }
