"""XBRL instance dimensional parser for geographic revenue disclosures."""

from __future__ import annotations

import logging
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from typing import Optional

log = logging.getLogger(__name__)

_SEC_INDEX = "https://www.sec.gov/Archives/edgar/data/{cik}/{accn}/index.json"
_SEC_FILE = "https://www.sec.gov/Archives/edgar/data/{cik}/{accn}/{name}"

_REVENUE_CONCEPTS = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "SalesRevenueNet",
    "SalesRevenueGoodsNet",
    "SalesRevenueServicesNet",
    "RevenueFromExternalCustomersByGeographicAreas",
    "RevenueFromContractsWithCustomers",
)

_GEO_AXIS_MARKERS = ("StatementGeographicalAxis", "GeographicDistributionAxis")
_SEGMENT_AXIS_MARKERS = ("StatementBusinessSegmentsAxis",)

# Known XBRL member local names → place codes (before _resolve_seg fallback).
_KNOWN_MEMBERS: dict[str, str] = {
    "domesticmember": "US",
    "unitedstatesmember": "US",
    "foreignmember": "INTL",
    "nonusmember": "INTL",
    "nonunitedstatesmember": "INTL",
    "outsideunitedstatesmember": "INTL",
    "emeamember": "EMEA",
    "europemember": "EUROPE",
    "asiapacificmember": "APAC",
    "asiamember": "APAC",
    "americasmember": "AMERICAS",
    "northamericamember": "NORTHAM",
    "latinamericamember": "LATAM",
    "southamericamember": "LATAM",
    "restofworldmember": "ROW",
    "restofasiamember": "APAC",
    "restofasiapacificmember": "APAC",
    "greaterchinamember": "GCHINA",
    "chinamember": "CN",
    "japanmember": "JP",
    "othercountriesmember": "INTL",
    "middleeastandafricamember": "MEA",
}


def local(tag: str) -> str:
    """Return the local part of a Clark-notation or prefixed XML tag."""
    return tag.split("}")[-1]


def _dim_local(dimension: str) -> str:
    """Local name of an explicitMember dimension attribute (QName or Clark)."""
    if not dimension:
        return ""
    if "}" in dimension:
        return dimension.split("}")[-1]
    return dimension.split(":")[-1]


def _axis_matches(dim_local_name: str, markers: tuple[str, ...]) -> bool:
    for m in markers:
        if dim_local_name.endswith(m) or m in dim_local_name:
            return True
    return False


def _is_allowed_companion(dim_local_name: str) -> bool:
    if "ConcentrationRisk" in dim_local_name:
        return True
    if dim_local_name.endswith("ConsolidationItemsAxis") or "ConsolidationItemsAxis" in dim_local_name:
        return True
    return False


def _humanize_member(base: str) -> str:
    """Insert spaces in CamelCase / RestOfAsia-style member stems."""
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", base)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", s)
    return s


def resolve_xbrl_member(member: str) -> Optional[str]:
    """Resolve an XBRL explicitMember value to an ISO2 / region code, or None."""
    if not member or not str(member).strip():
        return None
    raw = str(member).strip()

    # country:XX (ISO2 in the country: taxonomy)
    if raw.lower().startswith("country:"):
        code = raw.split(":", 1)[1].strip().upper()
        return code or None

    # Strip namespace prefix (us-gaap:EMEAMember, txn:RestOfAsiaMember)
    local_mem = raw.split(":")[-1] if ":" in raw else raw
    key = local_mem.lower()
    if key in _KNOWN_MEMBERS:
        return _KNOWN_MEMBERS[key]

    base = local_mem[:-6] if local_mem.endswith("Member") else local_mem
    if not base:
        return None
    key_base = (base + "Member").lower()
    if key_base in _KNOWN_MEMBERS:
        return _KNOWN_MEMBERS[key_base]

    spaced = _humanize_member(base)
    from ._parser import _resolve_seg
    return _resolve_seg(spaced)


def _is_revenue_concept(name: str) -> bool:
    if name in _REVENUE_CONCEPTS:
        return True
    return any(name.endswith(c) for c in _REVENUE_CONCEPTS)


def _parse_numeric(text: str | None) -> float | None:
    if text is None:
        return None
    s = text.strip().replace(",", "")
    if not s or s == "-":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _discover_instance_name(cik: str, accn: str) -> str | None:
    from ._parser import _get

    url = _SEC_INDEX.format(cik=int(cik), accn=accn)
    resp = _get(url, timeout=30)
    if not resp:
        return None
    try:
        data = resp.json()
    except Exception:
        return None
    items = data.get("directory", {}).get("item", [])
    if isinstance(items, dict):
        items = [items]
    for item in items:
        name = item.get("name") or ""
        lower = name.lower()
        if not lower.endswith("_htm.xml"):
            continue
        if any(lower.endswith(suf) for suf in ("_lab.xml", "_pre.xml", "_cal.xml", "_def.xml")):
            continue
        if lower == "filingsummary.xml" or "filingsummary" in lower:
            continue
        return name
    return None


def _download_instance(cik: str, accn: str, name: str) -> bytes | None:
    from ._parser import _get

    url = _SEC_FILE.format(cik=int(cik), accn=accn, name=name)
    resp = _get(url, timeout=60)
    if not resp:
        return None
    return resp.content


def _index_contexts(root: ET.Element) -> dict[str, dict]:
    """Map context id → {end_year, duration, members, kind, place_member}."""
    out: dict[str, dict] = {}
    for ctx in root:
        if local(ctx.tag) != "context":
            continue
        cid = ctx.get("id")
        if not cid:
            continue
        start = end = instant = None
        members: list[tuple[str, str]] = []
        for el in ctx.iter():
            ln = local(el.tag)
            if ln == "startDate" and el.text:
                start = el.text.strip()
            elif ln == "endDate" and el.text:
                end = el.text.strip()
            elif ln == "instant" and el.text:
                instant = el.text.strip()
            elif ln == "explicitMember":
                dim = _dim_local(el.get("dimension") or "")
                mem = (el.text or "").strip()
                if dim and mem:
                    members.append((dim, mem))

        # Revenue facts use duration contexts; ignore instant-only.
        if not (start and end):
            continue
        try:
            end_year = int(end[:4])
        except (TypeError, ValueError):
            continue

        kind, place_member = _classify_members(members)
        out[cid] = {
            "end_year": end_year,
            "duration": True,
            "members": members,
            "kind": kind,
            "place_member": place_member,
        }
    return out


def _classify_members(members: list[tuple[str, str]]) -> tuple[str | None, str | None]:
    """
    Return (kind, place_member) with kind in {'geo','segment'} or (None, None).

    Geo axis wins over segment axis on the same context (segment members ignored).
    Concentration-risk and ConsolidationItems companions are allowed; other axes reject.
    """
    geo_mems = [m for d, m in members if _axis_matches(d, _GEO_AXIS_MARKERS)]
    seg_mems = [m for d, m in members if _axis_matches(d, _SEGMENT_AXIS_MARKERS)]

    for d, _m in members:
        if _axis_matches(d, _GEO_AXIS_MARKERS):
            continue
        if _axis_matches(d, _SEGMENT_AXIS_MARKERS):
            continue
        if _is_allowed_companion(d):
            continue
        return None, None

    if geo_mems:
        return "geo", geo_mems[0]

    if seg_mems:
        if all(resolve_xbrl_member(m) is not None for m in seg_mems):
            return "segment", seg_mems[0]
        return None, None

    return None, None


def _collect_facts(
    root: ET.Element, contexts: dict[str, dict]
) -> tuple[dict[int, dict[str, float]], dict[int, dict[str, float]], dict[int, float]]:
    """Return (geo_by_year, segment_by_year, undimensioned_total_by_year).

    Undimensioned totals are the filing's same-period consolidated revenue facts
    (no geographic/segment axis). Place buckets never become the denominator —
    summing places and treating that sum as total_rev rescales partial rows to 100%.
    """
    geo_by_year: dict[int, dict[str, float]] = defaultdict(dict)
    seg_by_year: dict[int, dict[str, float]] = defaultdict(dict)
    undim_by_year: dict[int, float] = {}

    for el in root:
        ln = local(el.tag)
        if ln in ("context", "unit", "schemaRef", "roleRef", "arcroleRef", "linkbaseRef"):
            continue
        if not _is_revenue_concept(ln):
            continue
        # Skip nil facts
        nil = el.get("{http://www.w3.org/2001/XMLSchema-instance}nil")
        if nil and nil.lower() in ("true", "1"):
            continue
        cref = el.get("contextRef")
        if not cref or cref not in contexts:
            continue
        ctx = contexts[cref]
        val = _parse_numeric(el.text)
        if val is None:
            continue
        year = ctx["end_year"]

        # Undimensioned duration context = consolidated total candidate.
        if not ctx["members"]:
            prev = undim_by_year.get(year)
            if prev is None or abs(val) > abs(prev):
                undim_by_year[year] = val
            continue

        if not ctx["kind"] or not ctx["place_member"]:
            continue
        place = resolve_xbrl_member(ctx["place_member"])
        if place is None:
            continue

        bucket = geo_by_year if ctx["kind"] == "geo" else seg_by_year
        prev = bucket[year].get(place)
        # One value per place per year: keep largest absolute magnitude.
        if prev is None or abs(val) > abs(prev):
            bucket[year][place] = val

    return geo_by_year, seg_by_year, undim_by_year


def _pick_year(by_year: dict[int, dict[str, float]], period_fy: int | None) -> int | None:
    if period_fy is not None and period_fy in by_year and len(by_year[period_fy]) >= 2:
        return period_fy
    candidates = [y for y, places in by_year.items() if len(places) >= 2]
    return max(candidates) if candidates else None


def _result_from_year(
    by_year: dict[int, dict[str, float]],
    year: int,
    source: str,
    undim_by_year: dict[int, float] | None = None,
) -> tuple[dict | None, str | None]:
    from ._parser import _build_result

    place_vals = by_year[year]
    pairs = list(place_vals.items())
    # Denominator = filing consolidated total for the same period. Never sum(places):
    # that rescales whatever subset was extracted to 100% and hides dropped rows.
    total_rev = None
    if undim_by_year:
        total_rev = undim_by_year.get(year)
    if total_rev is None or total_rev <= 0:
        log.debug(
            "_result_from_year: no undimensioned consolidated total for %s year=%s",
            source,
            year,
        )
        return None, None
    result = _build_result(pairs, total_rev, year)
    if result is None:
        return None, None
    result["source"] = source
    return result, source


def parse_geo_revenue(
    cik: str, accn: str, period_fy: int | None = None
) -> tuple[dict | None, str | None]:
    """
    Parse geographic revenue from an EDGAR XBRL instance.

    Returns (result_dict, source) where source is 'xbrl_geo' or 'xbrl_segment',
    or (None, None) if nothing usable.
    """
    try:
        name = _discover_instance_name(cik, accn)
        if not name:
            return None, None
        raw = _download_instance(cik, accn, name)
        if not raw:
            return None, None
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as e:
            log.debug("XBRL parse error for %s/%s: %s", cik, accn, e)
            return None, None

        contexts = _index_contexts(root)
        geo_by_year, seg_by_year, undim_by_year = _collect_facts(root, contexts)

        geo_year = _pick_year(geo_by_year, period_fy)
        if geo_year is not None:
            result, source = _result_from_year(
                geo_by_year, geo_year, "xbrl_geo", undim_by_year
            )
            if result is not None:
                return result, source

        seg_year = _pick_year(seg_by_year, period_fy)
        if seg_year is not None:
            result, source = _result_from_year(
                seg_by_year, seg_year, "xbrl_segment", undim_by_year
            )
            if result is not None:
                return result, source

        return None, None
    except Exception as e:
        log.debug("parse_geo_revenue failed for %s/%s: %s", cik, accn, e)
        return None, None
