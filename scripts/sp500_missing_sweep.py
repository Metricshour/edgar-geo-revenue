#!/usr/bin/env python3
"""FilingSummary + fetch sweep over S&P 500 names missing from the geo dataset.

Reads /tmp/sp500-sweep/missing.csv (symbol,security,sector,cik).
Writes /tmp/sp500-sweep/results.jsonl and summary.md.

Classification (audit Categories A–G, approximate):
  recovered_ok     — fetch_geo_revenue_with_outcome returned data (was Category A/B/C/E miss)
  summary_geo_html — FilingSummary named a geo-revenue report but parse failed (A/B)
  summary_asset    — FilingSummary only asset/geo-info without revenue words
  segment_only     — outcome SEGMENT_ONLY or xbrl_segment-like detail without geo axis
  no_geo_report    — no FilingSummary geo hit and no parse
  no_filing / no_cik / coverage_low / labels_unresolved / parse_empty / other reasons
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import edgar_geo_revenue as egr
from edgar_geo_revenue._filing_summary import (
    _geo_score,
    fetch_filing_summary,
    list_reports,
)
from edgar_geo_revenue._parser import _latest_10k_accession

ROOT = Path("/tmp/sp500-sweep")
MISSING = ROOT / "missing.csv"
OUT_JSONL = ROOT / "results.jsonl"
OUT_MD = ROOT / "summary.md"


def _classify(row: dict) -> str:
    reason = row.get("reason") or ""
    if row.get("ok"):
        return "recovered_ok"
    if reason in ("no_cik", "no_filing"):
        return reason
    geo_reports = row.get("geo_reports") or []
    asset_reports = row.get("assetish_reports") or []
    if geo_reports and reason in ("coverage_low", "labels_unresolved", "parse_empty", "sum_over", "unit_fail"):
        return "summary_geo_html"  # Category A/B style: report exists, parse failed
    if geo_reports and reason == "no_geo_report":
        return "summary_geo_html"
    if asset_reports and not geo_reports:
        return "summary_asset"
    if reason == "segment_only":
        return "segment_only"
    if reason == "no_geo_report":
        return "no_geo_report"  # Category G-ish / no named report
    return reason or "other"


def _assetish(short_name: str) -> bool:
    s = short_name.lower()
    keys = ("long-lived", "geographic information", "property", "deposits", "loans")
    rev = ("revenue", "sales", "premiums")
    return any(k in s for k in keys) and not any(r in s for r in rev)


def main() -> int:
    ua = os.environ.get("EDGAR_GEO_USER_AGENT") or os.environ.get("EDGAR_GEO_REVENUE_USER_AGENT")
    if not ua:
        print("Set EDGAR_GEO_USER_AGENT first", file=sys.stderr)
        return 2
    egr.set_user_agent(ua)

    with MISSING.open() as f:
        missing = list(csv.DictReader(f))

    # Resume support: skip symbols already in jsonl
    done = set()
    if OUT_JSONL.exists():
        with OUT_JSONL.open() as f:
            for line in f:
                try:
                    done.add(json.loads(line)["symbol"])
                except Exception:
                    pass

    print(f"missing={len(missing)} already_done={len(done)}", flush=True)
    cik_map = egr.fetch_cik_map()

    with OUT_JSONL.open("a", encoding="utf-8") as out:
        for i, m in enumerate(missing, 1):
            sym = m["symbol"].strip().upper()
            if sym in done:
                continue
            t0 = time.time()
            # Resolve CIK: prefer SEC map; fall back to constituents CIK
            cik = egr.resolve_cik(sym, cik_map) or egr.resolve_cik(sym.replace(".", "-"), cik_map)
            if not cik and m.get("cik"):
                cik = str(m["cik"]).zfill(10)

            geo_reports: list[str] = []
            assetish_reports: list[str] = []
            all_short: list[str] = []
            accn: str | None = None
            if cik:
                try:
                    hit = _latest_10k_accession(cik)
                except Exception:
                    hit = None
                if hit:
                    accn = hit[0]
                    xml = fetch_filing_summary(cik, accn)
                    if xml:
                        reports = list_reports(xml)
                        all_short = [s for s, _ in reports]
                        scored = [
                            (s, h, _geo_score(s))
                            for s, h in reports
                            if _geo_score(s) is not None
                        ]
                        scored.sort(key=lambda t: t[2] or 0, reverse=True)
                        geo_reports = [f"{s} ({h})" for s, h, _ in scored]
                        assetish_reports = [s for s, _ in reports if _assetish(s)]

            outcome = egr.fetch_geo_revenue_with_outcome(sym, cik=cik)
            d = outcome.data or {}
            places = (d.get("segments") or []) + (d.get("region_segments") or [])
            row = {
                "symbol": sym,
                "security": m.get("security"),
                "sector": m.get("sector"),
                "cik": cik,
                "accession": outcome.accession or accn,
                "ok": outcome.ok,
                "reason": outcome.reason,
                "source": outcome.source or (d.get("source") if d else None),
                "detail": outcome.detail,
                "pct_coverage": d.get("pct_coverage"),
                "n_places": len(places),
                "places": places[:12],
                "geo_reports": geo_reports[:8],
                "assetish_reports": assetish_reports[:8],
                "n_reports": len(all_short),
                "elapsed_s": round(time.time() - t0, 2),
            }
            row["category"] = _classify(row)
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(
                f"[{i}/{len(missing)}] {sym:6} cat={row['category']:18} "
                f"reason={outcome.reason:16} source={str(row['source'] or '-'):14} "
                f"geo_r={len(geo_reports)} {row['elapsed_s']}s",
                flush=True,
            )

    # Summary
    rows = [json.loads(l) for l in OUT_JSONL.read_text().splitlines() if l.strip()]
    cats = Counter(r["category"] for r in rows)
    reasons = Counter(r["reason"] for r in rows)
    recovered = [r for r in rows if r["ok"]]
    lines = [
        f"# S&P 500 missing sweep ({len(rows)} tickers)",
        "",
        f"Source missing list: {MISSING} ({len(missing)} symbols).",
        f"Parser: edgar-geo-revenue {egr.__version__}.",
        "",
        "## Category counts",
        "",
    ]
    for k, v in cats.most_common():
        lines.append(f"- **{k}**: {v}")
    lines += ["", "## Reason counts", ""]
    for k, v in reasons.most_common():
        lines.append(f"- `{k}`: {v}")
    lines += ["", f"## Recovered ({len(recovered)})", ""]
    for r in recovered:
        lines.append(
            f"- **{r['symbol']}** ({r.get('sector')}): source={r.get('source')} "
            f"cov={r.get('pct_coverage')} places={r.get('n_places')} "
            f"reports={', '.join(r.get('geo_reports') or [])[:120]}"
        )
    # Geo report named but not recovered
    stuck = [r for r in rows if r["category"] == "summary_geo_html"]
    lines += ["", f"## FilingSummary geo report, parse failed ({len(stuck)})", ""]
    for r in stuck[:80]:
        lines.append(
            f"- **{r['symbol']}**: reason={r['reason']} detail={r.get('detail') or ''} "
            f"| {', '.join(r.get('geo_reports') or [])}"
        )
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT_MD} recovered={len(recovered)} cats={dict(cats)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
