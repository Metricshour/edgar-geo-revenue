"""edgar-geo-revenue: geographic revenue breakdowns from SEC EDGAR 10-K and 20-F filings.

    >>> import edgar_geo_revenue as egr
    >>> egr.set_user_agent("Your Name your@email.com")   # required: SEC 403s without it
    >>> egr.fetch_geo_revenue("ASML")
    {'fiscal_year': 2025, 'total_revenue_usd': 3.02e10,
     'segments': [('NL', 12.4), ...], 'region_segments': [...], 'pct_coverage': 100.0}

The User-Agent can also come from the EDGAR_GEO_USER_AGENT environment variable. It has
no default: SEC's fair-access policy rejects placeholder agents with HTTP 403, so calling
without one raises UserAgentNotSet rather than returning an empty result that would be
indistinguishable from a company genuinely disclosing no geographic breakdown.

As of 0.2.0 the fetch path tries XBRL instance facts first, then FilingSummary-targeted
HTML R-files, then the legacy blind R-file scan. Use ``fetch_geo_revenue_with_outcome``
when you need a typed rejection reason for coverage audits.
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
from ._outcomes import (
    ASSET_ONLY,
    COVERAGE_LOW,
    FetchOutcome,
    LABELS_UNRESOLVED,
    NO_CIK,
    NO_FILING,
    NO_GEO_REPORT,
    OK,
    PARSE_EMPTY,
    REASON_CODES,
    SEGMENT_ONLY,
    SUM_OVER,
    TIMEOUT,
    UNIT_FAIL,
    append_outcome_jsonl,
    get_last_outcome,
)

__version__ = "0.2.10"

__all__ = [
    "fetch_geo_revenue",
    "fetch_geo_revenue_with_outcome",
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
    "FetchOutcome",
    "get_last_outcome",
    "append_outcome_jsonl",
    "REASON_CODES",
    "OK",
    "NO_CIK",
    "NO_FILING",
    "NO_GEO_REPORT",
    "ASSET_ONLY",
    "SEGMENT_ONLY",
    "LABELS_UNRESOLVED",
    "COVERAGE_LOW",
    "SUM_OVER",
    "UNIT_FAIL",
    "TIMEOUT",
    "PARSE_EMPTY",
    "__version__",
]

_CIK_CACHE: dict[str, str] = {}


def fetch_geo_revenue(ticker: str, cik: str | None = None) -> dict | None:
    """Return the geographic revenue breakdown disclosed in a company's latest 10-K.

    ticker: US-listed ticker symbol, e.g. "ASML".
    cik:    optional 10-digit zero-padded CIK, skipping ticker resolution.

    Returns None when the company disclosed no geographic breakdown, which is a
    legitimate and common outcome rather than an error. For a typed rejection
    reason see ``fetch_geo_revenue_with_outcome``.
    """
    return fetch_geo_revenue_with_outcome(ticker, cik=cik).data


def fetch_geo_revenue_with_outcome(ticker: str, cik: str | None = None) -> FetchOutcome:
    """Like ``fetch_geo_revenue`` but always returns a ``FetchOutcome`` with reason/source."""
    global _CIK_CACHE
    symbol = (ticker or "").strip().upper()
    if cik is None:
        if not _CIK_CACHE:
            _CIK_CACHE = fetch_cik_map()
        cik = resolve_cik(symbol, _CIK_CACHE)
    if not cik:
        outcome = FetchOutcome(ticker=symbol, reason=NO_CIK, detail="ticker not in SEC company_tickers")
        from ._outcomes import set_last_outcome
        set_last_outcome(outcome)
        return outcome
    data = _fetch_geo_revenue_by_cik(cik, symbol)
    outcome = get_last_outcome()
    if outcome is None:
        # Defensive: _fetch_geo_revenue should always set an outcome.
        outcome = FetchOutcome(
            ticker=symbol,
            reason=OK if data else PARSE_EMPTY,
            data=data,
            cik=cik,
            source=(data or {}).get("source") if data else None,
        )
        from ._outcomes import set_last_outcome
        set_last_outcome(outcome)
    return outcome
