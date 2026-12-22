"""Regenerate docs/openapi.json and docs/SAMPLE_OUTPUT.md from the live app.

Usage (from the project root):
    python3 scripts/build_docs.py

Runs the full pytest suite (mocked + live smoke), captures the summary line,
then records real request/response pairs for every endpoint (live OFAC SDN
CSV downloads: sdn.csv, alt.csv, sdn_comments.csv) into docs/SAMPLE_OUTPUT.md.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.sources import clear_cache  # noqa: E402

DOCS = ROOT / "docs"


def _j(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def _for_doc(payload: dict) -> dict:
    """Drop the repeated ~35-line screening_model block from displayed responses."""
    return {k: v for k, v in payload.items() if k != "screening_model"}


def _run_pytest() -> str:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--no-header"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    lines = [ln for ln in out.strip().splitlines() if ln.strip()]
    summary = lines[-1] if lines else "(no pytest output)"
    if proc.returncode != 0:
        print(out)
        raise SystemExit(f"pytest failed with exit code {proc.returncode}")
    return summary


def _post(client: TestClient, path: str, body: dict) -> dict:
    r = client.post(path, json=body)
    if r.status_code != 200:
        raise SystemExit(f"live call failed: POST {path} -> {r.status_code} {r.text[:300]}")
    return r.json()


def _get(client: TestClient, path: str, params: dict | None = None) -> dict:
    r = client.get(path, params=params)
    if r.status_code != 200:
        raise SystemExit(f"live call failed: GET {path} -> {r.status_code} {r.text[:300]}")
    return r.json()


def _matches_table(matches: list[dict]) -> list[str]:
    rows = [
        "| ent_num | SDN name | Type | Score | Method | Matched name (alias type) | Programs |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for m in matches:
        who = m["matched_name"]
        if m["matched_alias"]:
            who = f"{who} ({m['alias_type']})"
        rows.append(
            f"| {m['ent_num']} | {m['sdn_name']} | {m['sdn_type']} | {m['match_score']} | "
            f"{m['match_type']} | {who} | {', '.join(m['programs']) or '—'} |"
        )
    return rows


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    clear_cache()
    client = TestClient(app)

    # ---- static OpenAPI (for RapidAPI / API.market / Zyla import)
    spec = client.get("/openapi.json").json()
    (DOCS / "openapi.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # ---- full pytest (mocked + live)
    pytest_summary = _run_pytest()

    # ---- live request/response pairs
    clear_cache()
    health = client.get("/health").json()

    putin = _post(client, "/v1/screen", {"name": "Vladimir Putin"})
    sberbank = _post(client, "/v1/screen", {"name": "Sberbank of Russia PJSC", "limit": 3})
    stack = _post(client, "/v1/screen", {"name": "Sberbank", "limit": 3, "program": "RUSSIA-EO14024"})
    alias_hit = _post(client, "/v1/screen", {"name": "SBERBANK OF RUSSIA"})
    typo = _post(client, "/v1/screen", {"name": "Vladmir Vladimirovich", "limit": 3})
    crypto = _post(client, "/v1/screen", {"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"})
    imo = _post(client, "/v1/screen", {"name": "7406784"})
    clear = _post(client, "/v1/screen", {"name": "Totally Unrelated Company XYZ 98765"})
    batch = _post(
        client,
        "/v1/batch-screen",
        {"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"]},
    )
    programs_all = _get(client, "/v1/programs")
    programs_iran = _get(client, "/v1/programs", {"q": "iran"})

    err_missing = client.post("/v1/screen", json={}).json()
    err_blank = client.post("/v1/screen", json={"name": "   "}).json()
    err_program = client.post("/v1/screen", json={"name": "Putin", "program": "NOPE"}).json()
    err_entity = client.post("/v1/screen", json={"name": "Putin", "entity_type": "company"}).json()
    err_batch = client.post("/v1/batch-screen", json={"names": ["a"] * 51}).json()

    meta = putin["list_meta"]

    md: list[str] = []
    md.append("# SAMPLE_OUTPUT — US Sanctions & OFAC SDN Screening API")
    md.append("")
    md.append(f"- Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    md.append(f"- API version: **{health['version']}** · service: `{health['service']}`")
    md.append(f"- pytest result (mock + live): `{pytest_summary}`")
    md.append(
        f"- Live OFAC SDN list: **{meta['entry_count']:,}** entries · **{meta['alias_count']:,}** aliases · "
        f"**{meta['program_count']}** programs · **{meta['digital_currency_address_count']:,}** digital currency "
        f"addresses · list Last-Modified **{meta['last_modified']}** (published {meta['published_date']})"
    )
    md.append("")
    md.append(
        "All responses below were produced live: FastAPI `TestClient` → real U.S. Treasury OFAC SDN "
        "downloads (`www.treasury.gov/ofac/downloads/sdn.csv` → OFAC publication service, `alt.csv`, "
        "`sdn_comments.csv`; no API keys, declarative User-Agent). OFAC updates the SDN list on its own "
        "schedule, so entry counts, scores and hit lists may differ when you re-run. Every response is "
        "wrapped in the common envelope (`api_version`, `service`, `endpoint`, `request_id`, `generated_at`). "
        "The identical `screening_model` block is returned by every screening endpoint and omitted from the "
        "JSON below for brevity — see `GET /` for the same model."
    )
    md.append("")

    md.append("## 1. GET /health")
    md.append("")
    md.append("```json")
    md.append(_j(health))
    md.append("```")
    md.append("")

    md.append("## 2. POST /v1/screen — individual (\"Vladimir Putin\")")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "Vladimir Putin"}\'')
    md.append("```")
    md.append("")
    md.append(
        f"Result: `screening_decision` **{putin['screening_decision']}** · `top_match_score` "
        f"**{putin['top_match_score']}** · `match_count` **{putin['match_count']}**"
    )
    md.append("")
    md.extend(_matches_table(putin["matches"]))
    md.append("")
    md.append("Decision rationale:")
    md.append("")
    for line in putin["decision_rationale"]:
        md.append(f"- {line}")
    md.append("")
    md.append("Response (full JSON):")
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(putin)))
    md.append("```")
    md.append("")

    md.append("## 3. POST /v1/screen — company name with legal suffix (\"Sberbank of Russia PJSC\")")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "Sberbank of Russia PJSC", "limit": 3}\'')
    md.append("```")
    md.append("")
    md.append(
        f"Result: `screening_decision` **{sberbank['screening_decision']}** · `top_match_score` "
        f"**{sberbank['top_match_score']}** · `match_count` **{sberbank['match_count']}**"
    )
    md.append("")
    md.extend(_matches_table(sberbank["matches"]))
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(sberbank)))
    md.append("```")
    md.append("")

    md.append("## 4. POST /v1/screen — alias match (\"SBERBANK OF RUSSIA\")")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "SBERBANK OF RUSSIA"}\'')
    md.append("```")
    md.append("")
    top = alias_hit["matches"][0]
    md.append(
        f"Result: `screening_decision` **{alias_hit['screening_decision']}** · `match_score` "
        f"**{top['match_score']}** · `matched_alias` **{top['matched_alias']}** (`{top['alias_type']}`) · "
        f"`matched_name` **{top['matched_name']}** · `sdn_name` **{top['sdn_name']}**"
    )
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(alias_hit)))
    md.append("```")
    md.append("")

    md.append("## 5. POST /v1/screen — program filter (\"Sberbank\", `program: RUSSIA-EO14024`)")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "Sberbank", "limit": 3, "program": "RUSSIA-EO14024"}\'')
    md.append("```")
    md.append("")
    md.append(
        f"Result: `screening_decision` **{stack['screening_decision']}** · `top_match_score` "
        f"**{stack['top_match_score']}** · `match_count` **{stack['match_count']}**"
    )
    md.append("")
    md.extend(_matches_table(stack["matches"]))
    md.append("")

    md.append("## 6. POST /v1/screen — typo (\"Vladmir Vladimirovich\")")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "Vladmir Vladimirovich", "limit": 3}\'')
    md.append("```")
    md.append("")
    md.append(
        f"Result: `screening_decision` **{typo['screening_decision']}** · `top_match_score` "
        f"**{typo['top_match_score']}** · `match_count` **{typo['match_count']}**"
    )
    md.append("")
    md.extend(_matches_table(typo["matches"]))
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(typo)))
    md.append("```")
    md.append("")

    md.append("## 7. POST /v1/screen — digital currency (crypto wallet) address")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"}\'')
    md.append("```")
    md.append("")
    top = crypto["matches"][0]
    md.append(
        f"Result: `screening_decision` **{crypto['screening_decision']}** · `match_type` **{top['match_type']}** · "
        f"`match_score` **{top['match_score']}** · `sdn_name` **{top['sdn_name']}** (ent_num {top['ent_num']}, "
        f"programs {', '.join(top['programs'])})"
    )
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(crypto)))
    md.append("```")
    md.append("")

    md.append("## 8. POST /v1/screen — vessel IMO number (\"7406784\")")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "7406784"}\'')
    md.append("```")
    md.append("")
    top = imo["matches"][0]
    md.append(
        f"Result: `screening_decision` **{imo['screening_decision']}** · `match_type` **{top['match_type']}** · "
        f"`sdn_name` **{top['sdn_name']}** · `vessel_type` **{top['vessel_type']}** · `vessel_flag` "
        f"**{top['vessel_flag']}** · `imo_number` **{top['imo_number']}**"
    )
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(imo)))
    md.append("```")
    md.append("")

    md.append("## 9. POST /v1/screen — CLEAR (\"Totally Unrelated Company XYZ 98765\")")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"name": "Totally Unrelated Company XYZ 98765"}\'')
    md.append("```")
    md.append("")
    md.append(
        f"Result: `screening_decision` **{clear['screening_decision']}** · `top_match_score` "
        f"**{clear['top_match_score']}** · `matches` **{len(clear['matches'])}**"
    )
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(clear)))
    md.append("```")
    md.append("")

    md.append("## 10. POST /v1/batch-screen — 3 names")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/batch-screen" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"]}\'')
    md.append("```")
    md.append("")
    s = batch["summary"]
    md.append(
        f"Result: `total_screened` **{s['total_screened']}** · `block_and_escalate` "
        f"**{s['block_and_escalate']}** · `manual_review` **{s['manual_review']}** · `clear` "
        f"**{s['clear']}** · `max_match_score` **{s['max_match_score']}**"
    )
    md.append("")
    md.append("| # | Name | Decision | Top score | Match count | Top SDN name |")
    md.append("| --- | --- | --- | --- | --- | --- |")
    for i, item in enumerate(batch["results"], 1):
        top_name = item["matches"][0]["sdn_name"] if item["matches"] else "—"
        md.append(
            f"| {i} | {item['name']} | {item['screening_decision']} | {item['top_match_score']} | "
            f"{item['match_count']} | {top_name} |"
        )
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(batch)))
    md.append("```")
    md.append("")

    md.append("## 11. GET /v1/programs")
    md.append("")
    md.append("```bash")
    md.append('curl "$BASE_URL/v1/programs"')
    md.append("```")
    md.append("")
    md.append(
        f"Result: `program_count` **{programs_all['program_count']}** · `total_entries` "
        f"**{programs_all['total_entries']}** · top 15 programs below (full list in the JSON after them)."
    )
    md.append("")
    md.append("| Program | Family | Entries | Label |")
    md.append("| --- | --- | --- | --- |")
    for p in programs_all["programs"][:15]:
        md.append(
            f"| {p['program']} | {p['family']} | {p['entry_count']} | {p['label'] or '—'} |"
        )
    md.append("")
    md.append("Response (programs list truncated to the top 15 for this document; the live call returns all):")
    md.append("")
    doc_programs = dict(programs_all)
    doc_programs["programs"] = programs_all["programs"][:15]
    doc_programs["programs_truncated_in_doc"] = True
    md.append("```json")
    md.append(_j(_for_doc(doc_programs)))
    md.append("```")
    md.append("")
    md.append(
        f"`GET /v1/programs?q=iran` → `programs_returned` **{programs_iran['programs_returned']}**: "
        + ", ".join(f"`{p['program']}`" for p in programs_iran["programs"])
    )
    md.append("")

    md.append("## 12. Error responses")
    md.append("")
    md.append("`POST /v1/screen` with `{}` → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_missing))
    md.append("```")
    md.append("")
    md.append("`POST /v1/screen` with `{\"name\": \"   \"}` → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_blank))
    md.append("```")
    md.append("")
    md.append("`POST /v1/screen` with an unknown program filter → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_program))
    md.append("```")
    md.append("")
    md.append("`POST /v1/screen` with an invalid `entity_type` → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_entity))
    md.append("```")
    md.append("")
    md.append("`POST /v1/batch-screen` with 51 names → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_batch))
    md.append("```")
    md.append("")
    md.append(
        "Validation failures return HTTP **422** (`detail` string or Pydantic error list); when "
        "`RAPIDAPI_PROXY_SECRET` is configured, a missing/invalid `X-RapidAPI-Proxy-Secret` returns **401**; "
        "when the OFAC download is unreachable or returns an unusable response, the API returns **503**. "
        "If only `alt.csv` or `sdn_comments.csv` fails, screening still works with `list_meta.partial: true` "
        "and the failed file listed in `list_meta.sources_failed`."
    )
    md.append("")

    md.append("## 13. Reproduce")
    md.append("")
    md.append("```bash")
    md.append("cd monetization_2500/rapidapi-08-ofac-screening")
    md.append("python3 -m pytest -q                  # 53 tests (48 mocked/unit + 5 live)")
    md.append("python3 -m pytest -q -m 'not live'    # mocked/unit only (offline)")
    md.append("uvicorn app.main:app --reload --port 8000")
    md.append("curl -s http://127.0.0.1:8000/health")
    md.append("curl -s -X POST http://127.0.0.1:8000/v1/screen \\")
    md.append("  -H 'Content-Type: application/json' \\")
    md.append('  -d \'{"name": "Vladimir Putin"}\'')
    md.append("curl -s 'http://127.0.0.1:8000/v1/programs'")
    md.append("```")
    md.append("")

    (DOCS / "SAMPLE_OUTPUT.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote docs/openapi.json and docs/SAMPLE_OUTPUT.md")
    print("pytest:", pytest_summary)
    print(
        "live summary:",
        {
            "putin_decision": putin["screening_decision"],
            "putin_top_score": putin["top_match_score"],
            "sberbank_decision": sberbank["screening_decision"],
            "alias_hit_score": alias_hit["top_match_score"],
            "typo_decision": typo["screening_decision"],
            "typo_top_score": typo["top_match_score"],
            "crypto_match_type": crypto["matches"][0]["match_type"],
            "imo_sdn_name": imo["matches"][0]["sdn_name"],
            "clear_decision": clear["screening_decision"],
            "batch_summary": batch["summary"],
            "program_count": programs_all["program_count"],
            "entry_count": meta["entry_count"],
            "alias_count": meta["alias_count"],
            "list_last_modified": meta["last_modified"],
        },
    )


if __name__ == "__main__":
    main()
