"""Locate geographic revenue R-files via EDGAR FilingSummary.xml."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Optional

# Phrases that mark a report as geo-relevant (matched case-insensitively as substrings).
_GEO_POSITIVE = (
    "geographic",
    "geography",
    "by geographic",
    "geographic area",
    "geographic region",
    "revenue disaggregat",
    "disaggregation of revenue",
    "segment and geographic",
    "geographic information",
    "premiums by geographic",
    "net premiums by geographic",
)

# Titles that look like asset / non-revenue geo notes unless revenue words are also present.
_ASSET_ONLY = (
    "long-lived",
    "property plant",
    "pp&e",
    "deposits",
    "loans",
    "collateral",
    "income tax",
)

_REVENUE_WORDS = ("revenue", "sales", "premiums")


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def fetch_filing_summary(cik: str, accn: str) -> Optional[str]:
    """GET FilingSummary.xml for *cik*/*accn*; return text or None."""
    from ._parser import _get

    base_cik = str(int(cik))
    url = f"https://www.sec.gov/Archives/edgar/data/{base_cik}/{accn}/FilingSummary.xml"
    r = _get(url)
    if r is None:
        return None
    return r.text


def list_reports(summary_xml: str) -> list[tuple[str, str]]:
    """Return (ShortName, HtmlFileName) for each Report in *summary_xml*."""
    root = ET.fromstring(summary_xml)
    reports: list[tuple[str, str]] = []
    for el in root.iter():
        if _local_name(el.tag) != "Report":
            continue
        short_name: Optional[str] = None
        html_name: Optional[str] = None
        for child in el:
            name = _local_name(child.tag)
            if name == "ShortName":
                short_name = (child.text or "").strip()
            elif name == "HtmlFileName":
                html_name = (child.text or "").strip()
        if short_name and html_name:
            reports.append((short_name, html_name))
    return reports


def _geo_score(short_name: str) -> Optional[int]:
    """Score a ShortName for geo relevance; None means skip."""
    s = short_name.lower()
    if not any(p in s for p in _GEO_POSITIVE):
        return None

    has_revenue = any(w in s for w in _REVENUE_WORDS)
    is_asset = any(a in s for a in _ASSET_ONLY)
    if is_asset and not has_revenue:
        return None

    # Explicit revenue-by-geo titles outrank vague segment+geo notes.
    if "revenue by geographic" in s or "schedule of revenue by" in s:
        score = 100
    elif "net premiums by geographic" in s or "premiums by geographic" in s:
        score = 90
    elif "revenue disaggregat" in s or "disaggregation of revenue" in s:
        score = 80
    elif "geographic information" in s or "geographic area" in s or "geographic region" in s:
        score = 60
    elif "segment and geographic" in s:
        score = 40
    else:
        # Catch-all for "geographic" / "geography" / "by geographic"
        score = 50

    if has_revenue:
        score += 15
    if is_asset:
        score -= 30
    return score


def rank_geo_reports(reports: list[tuple[str, str]]) -> list[str]:
    """Return HtmlFileNames for geo-relevant reports, best score first (deduped)."""
    scored: list[tuple[int, str]] = []
    for short_name, html_name in reports:
        score = _geo_score(short_name)
        if score is None:
            continue
        scored.append((score, html_name))

    scored.sort(key=lambda x: x[0], reverse=True)

    seen: set[str] = set()
    ordered: list[str] = []
    for _score, html_name in scored:
        if html_name in seen:
            continue
        seen.add(html_name)
        ordered.append(html_name)
    return ordered


def geo_r_files(cik: str, accn: str) -> list[str]:
    """Fetch FilingSummary and return ranked geo HtmlFileNames, or [] on failure."""
    try:
        summary = fetch_filing_summary(cik, accn)
        if not summary:
            return []
        return rank_geo_reports(list_reports(summary))
    except Exception:
        return []
