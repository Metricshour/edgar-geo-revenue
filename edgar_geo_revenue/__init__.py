"""edgar-geo-revenue — geographic revenue breakdowns from SEC EDGAR 10-K filings.

    >>> import edgar_geo_revenue as egr
    >>> egr.set_user_agent("Your Name your@email.com")   # required: SEC 403s without it
    >>> egr.fetch_geo_revenue("ASML")
    {'fiscal_year': 2025, 'total_revenue_usd': 3.02e10,
     'segments': [('NL', 12.4), ...], 'region_segments': [...], 'pct_coverage': 100.0}

The User-Agent can also come from the EDGAR_GEO_USER_AGENT environment variable. It has
no default: SEC's fair-access policy rejects placeholder agents with HTTP 403, so calling
without one raises UserAgentNotSet rather than returning an empty result that would be
indistinguishable from a company genuinely disclosing no geographic breakdown.
"""

from ._parser import (
    REGION_SPLITS,
    SEG_MAP,
    UserAgentNotSet,
    set_user_agent,
)
from ._parser import (
    _build_result as build_result,
    _fetch_cik_map as fetch_cik_map,
    _fetch_geo_revenue as _fetch_geo_revenue_by_cik,
    _find_geo_r_file as find_geo_r_file,
    _find_geo_table as find_geo_table,
    _latest_10k_accession as latest_10k_accession,
    _parse_geo_table as parse_geo_table,
    _resolve_cik as resolve_cik,
    _resolve_seg as resolve_segment_label,
)

__version__ = "0.1.1"

__all__ = [
    "fetch_geo_revenue",
    "resolve_cik",
    "fetch_cik_map",
    "latest_10k_accession",
    "find_geo_r_file",
    "find_geo_table",
    "parse_geo_table",
    "build_result",
    "resolve_segment_label",
    "set_user_agent",
    "UserAgentNotSet",
    "SEG_MAP",
    "REGION_SPLITS",
    "__version__",
]

_CIK_CACHE: dict[str, str] = {}


def fetch_geo_revenue(ticker: str, cik: str | None = None) -> dict | None:
    """Return the geographic revenue breakdown disclosed in a company's latest 10-K.

    ticker: US-listed ticker symbol, e.g. "ASML".
    cik:    optional 10-digit zero-padded CIK, skipping ticker resolution.

    Returns None when the company disclosed no geographic breakdown, which is a
    legitimate and common outcome rather than an error: in a 463-filer audit, a large
    share of "no data" results were companies that genuinely do not disclose one.

    The returned dict contains fiscal_year, total_revenue_usd, and per-place rows. A
    company reporting only at region level ("Europe", "Asia Pacific") yields region rows
    and NOT invented per-country numbers — see the note in the README on why.
    """
    global _CIK_CACHE
    if cik is None:
        if not _CIK_CACHE:
            _CIK_CACHE = fetch_cik_map()
        cik = resolve_cik(ticker, _CIK_CACHE)
    if not cik:
        return None
    return _fetch_geo_revenue_by_cik(cik, ticker)
