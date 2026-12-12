"""Pure-Python extraction of geographic revenue disclosures from SEC EDGAR 10-K and 20-F filings.

Extracted from the MetricsHour production pipeline. No database, no Celery, no state:
give it a ticker, it returns the geographic revenue breakdown the company actually
disclosed, or None when the company did not disclose one.

The hard part is not fetching the filing. It is that "revenue by geography" has no
standard location, table shape, or label vocabulary in EDGAR. This module encodes the
table-selection and label-resolution rules that survived a production audit of 463 SEC
filers, including the negative results: which heuristics produce wrong numbers and are
therefore deliberately absent.
"""

import logging
import os
import re
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup

log = logging.getLogger(__name__)


class UserAgentNotSet(RuntimeError):
    """Raised when SEC would be called without a real contact address.

    This is a hard error rather than a None return because `fetch_geo_revenue` documents
    None as the legitimate "company disclosed no breakdown" outcome. Letting an
    unconfigured User-Agent fall through would make a blocked request indistinguishable
    from a genuine non-disclosure, which is the worst possible failure mode for a library
    whose whole job is telling those two cases apart.
    """


# SEC's fair-access policy requires a User-Agent that identifies the requester with a real
# contact address, and rate-limits to ~10 req/s. Requests carrying a generic or placeholder
# agent are answered with HTTP 403, so there is no usable default here — the caller must
# supply one, via set_user_agent() or the EDGAR_GEO_USER_AGENT environment variable.
# See https://www.sec.gov/os/webmaster-faq#developers
_UA_ENV_VARS = ('EDGAR_GEO_USER_AGENT', 'EDGAR_GEO_REVENUE_USER_AGENT')

USER_AGENT: Optional[str] = next(
    (os.environ[v] for v in _UA_ENV_VARS if os.environ.get(v, '').strip()), None
)


def set_user_agent(value: str) -> None:
    """Set the User-Agent sent to SEC. Must be a real contact, e.g. "Name you@example.com"."""
    global USER_AGENT
    if not value or not value.strip():
        raise ValueError('User-Agent must be a non-empty contact string')
    USER_AGENT = value.strip()


def _headers() -> dict[str, str]:
    """Build request headers, refusing to call SEC without a contact address.

    Built per-request rather than cached in a module constant so that set_user_agent()
    takes effect immediately. The previous module-level HEADERS dict was re-exported by
    __init__, so callers held a stale copy that set_user_agent() could never update.
    """
    if not USER_AGENT:
        raise UserAgentNotSet(
            'SEC requires a User-Agent with a real contact address and returns HTTP 403 '
            'without one. Set it before calling:\n'
            '    import edgar_geo_revenue as egr\n'
            '    egr.set_user_agent("Your Name your@email.com")\n'
            'or export EDGAR_GEO_USER_AGENT="Your Name your@email.com"'
        )
    return {'User-Agent': USER_AGENT, 'Accept-Encoding': 'gzip, deflate'}


SEC_TICKERS_URL  = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS  = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_R_FILE       = "https://www.sec.gov/Archives/edgar/data/{cik}/{accn}/R{n}.htm"

# Keywords that indicate a geographic segment note
GEO_KEYWORDS = [
    ("Americas",       "Greater China"),
    ("Americas",       "Asia Pacific"),
    ("North America",  "Europe",        "Asia"),
    ("EMEA",           "Asia Pacific"),
    ("United States",  "International"),
    ("Domestic",       "International"),
    ("U.S.",           "International"),
    ("United States",  "Europe",        "China"),
    ("United States",  "Japan"),
    ("Geographic",     "Net sales"),
]

# ── Segment label → ISO2 (single country) or region key ───────────────────────
# Region keys (UPPER) are resolved via REGION_SPLITS below.
SEG_MAP: dict[str, str] = {
    # US-centric
    "united states":           "US",
    "u.s.":                    "US",
    "us":                      "US",
    "domestic":                "US",
    "united states of america":"US",

    # Regions (upper = resolved via REGION_SPLITS)
    "americas":                "AMERICAS",
    "north america":           "NORTHAM",
    # Combined US+Canada labels are how many filers name their North America segment.
    # Without explicit entries the partial-match scan below resolves them to whichever
    # mapped key happens to be LONGEST, silently filing a two-country subtotal under one
    # country: MNST's "U.S. and Canada" 61.16% and MAR's "U.S. & Canada" 73.89% were both
    # stored as CANADA (2026-07-30 audit). Same precedent as "japan and korea" -> JPKR.
    "u.s. and canada":         "NORTHAM",
    "u.s. & canada":           "NORTHAM",
    "us and canada":           "NORTHAM",
    "us & canada":             "NORTHAM",
    "united states and canada":"NORTHAM",
    "united states & canada":  "NORTHAM",
    "u.s./canada":             "NORTHAM",
    "u.s. and canadian":       "NORTHAM",
    "canada and the united states": "NORTHAM",
    "u.s., canada and mexico": "NORTHAM",
    "u.s., canada & mexico":   "NORTHAM",
    # Qualified single-country forms — listed explicitly so the multi-country guard in
    # _resolve_seg does not read them as two separate countries and skip them.
    "hong kong, china":        "HK",
    "hong kong sar":           "HK",
    "hong kong sar, china":    "HK",
    "taiwan, china":           "TW",
    "macau, china":            "MO",
    "latin america":           "LATAM",
    "south america":           "LATAM",
    "europe":                  "EUROPE",
    "emea":                    "EMEA",
    # Oxford-comma forms: "middle east and africa" is not contiguous in these, so the
    # partial matcher sees only "europe" and files the whole EMEA bucket as Europe.
    # _COMBINED_PLACE_SETS cannot help — it needs two matches, and there is only one.
    "europe, the middle east, and africa": "EMEA",
    "europe, middle east, and africa":     "EMEA",
    # Same shape: only "south america" matches, so this lands on LATAM without the entry.
    "north and south america":             "AMERICAS",
    "middle east and africa":  "MEA",
    "middle east & africa":    "MEA",
    "asia pacific":            "APAC",
    "asia-pacific":            "APAC",
    "apac":                    "APAC",
    "rest of asia pacific":    "APAC",
    "rest of asia":            "APAC",
    "rest of world":           "ROW",
    "rest of the world":       "ROW",
    "international":           "INTL",
    "other international":     "INTL",
    "other int'l":             "INTL",
    # Bare "other" / "all other" stay None in SEG_MAP; _resolve_seg promotes
    # stand-alone residual labels to ROW (see _RESIDUAL_LABELS). Nested
    # "U.S. | Other" must keep resolving to None.
    "other":                   None,
    "all other":               None,
    "others":                  None,
    "corporate":               None,
    "other countries":         "INTL",   # MSFT / SAP style
    "all other countries":     "INTL",
    "non-u.s.":                "INTL",   # Microsoft alt label
    "non-us":                  "INTL",
    "non us":                  "INTL",
    "foreign":                 "INTL",
    "outside the united states": "INTL",
    "outside united states":   "INTL",
    "outside u.s.":            "INTL",
    "outside the u.s.":        "INTL",
    "outside us":              "INTL",
    "u.s. and territories":    "US",
    "united states and territories": "US",
    "worldwide":               None,
    "western europe":          "EUROPE",
    "eastern europe":          "EUROPE",
    "greater europe":          "EUROPE",
    "nordics":                 "EUROPE",
    "benelux":                 "EUROPE",
    "dach":                    "EUROPE",
    "iberia":                  "EUROPE",
    "oceania":                 "APAC",
    "australasia":             "APAC",
    "middle east":             "MEA",
    "africa":                  "MEA",
    "sub-saharan africa":      "MEA",
    "caribbean":               "LATAM",
    "central america":         "LATAM",
    "andean":                  "LATAM",
    "southern cone":           "LATAM",
    "asia excluding japan":    "APAC",
    "asia, excluding japan":   "APAC",
    "rest of europe":          "EUROPE",
    "puerto rico":             "PR",
    "guam":                    "GU",

    # Individual countries
    "canada":                  "CA",
    "mexico":                  "MX",
    "brazil":                  "BR",
    "argentina":               "AR",
    "chile":                   "CL",
    "colombia":                "CO",
    "united kingdom":          "GB",
    "uk":                      "GB",
    "germany":                 "DE",
    "france":                  "FR",
    "italy":                   "IT",
    "spain":                   "ES",
    "netherlands":             "NL",
    "switzerland":             "CH",
    "sweden":                  "SE",
    "norway":                  "NO",
    "denmark":                 "DK",
    "austria":                 "AT",
    "belgium":                 "BE",
    "poland":                  "PL",
    "russia":                  "RU",
    "turkey":                  "TR",
    "greater china":           "GCHINA",
    "china":                   "CN",
    "china mainland":          "CN",
    "people's republic of china": "CN",
    "mainland china":          "CN",
    "prc":                     "CN",
    "hong kong":               "HK",
    "taiwan":                  "TW",
    "japan":                   "JP",
    "south korea":             "KR",
    "korea":                   "KR",
    "india":                   "IN",
    "australia":               "AU",
    "new zealand":             "NZ",
    "singapore":               "SG",
    "indonesia":               "ID",
    "thailand":                "TH",
    "malaysia":                "MY",
    "philippines":             "PH",
    "vietnam":                 "VN",
    "saudi arabia":            "SA",
    "uae":                     "AE",
    "united arab emirates":    "AE",
    "israel":                  "IL",
    "egypt":                   "EG",
    "south africa":            "ZA",
    "nigeria":                 "NG",
    "kenya":                   "KE",
    "ghana":                   "GH",
    "uganda":                  "UG",
    "niger":                   "NE",
    "burkina faso":            "BF",
    "bangladesh":              "BD",
    "costa rica":              "CR",
    "paraguay":                "PY",
    "peru":                    "PE",
    "japan & korea":           "JPKR",
    "japan and korea":         "JPKR",
}

# Regional splits: each key maps to [(iso2, weight)] — weights sum to 1.0
REGION_SPLITS: dict[str, list[tuple[str, float]]] = {
    "AMERICAS": [("US", 0.87), ("CA", 0.05), ("MX", 0.04), ("BR", 0.03), ("AR", 0.01)],
    "NORTHAM":  [("US", 0.88), ("CA", 0.08), ("MX", 0.04)],
    "LATAM":    [("BR", 0.42), ("MX", 0.25), ("AR", 0.12), ("CO", 0.08), ("CL", 0.07), ("PE", 0.06)],
    "EUROPE":   [("DE", 0.20), ("GB", 0.16), ("FR", 0.12), ("IT", 0.09), ("ES", 0.08),
                 ("NL", 0.07), ("CH", 0.06), ("SE", 0.05), ("BE", 0.04), ("PL", 0.04), ("AT", 0.04), ("DK", 0.05)],
    "EMEA":     [("DE", 0.14), ("GB", 0.12), ("FR", 0.09), ("IT", 0.07), ("ES", 0.06),
                 ("NL", 0.06), ("SA", 0.06), ("AE", 0.05), ("CH", 0.05), ("SE", 0.04),
                 ("ZA", 0.04), ("IL", 0.04), ("TR", 0.04), ("BE", 0.04), ("PL", 0.04), ("AT", 0.03), ("EG", 0.03)],
    "MEA":      [("SA", 0.25), ("AE", 0.20), ("ZA", 0.15), ("IL", 0.12), ("EG", 0.10), ("NG", 0.08), ("KE", 0.10)],
    "APAC":     [("CN", 0.42), ("JP", 0.18), ("KR", 0.12), ("AU", 0.10), ("IN", 0.08), ("SG", 0.05), ("TW", 0.05)],
    "GCHINA":   [("CN", 0.83), ("TW", 0.10), ("HK", 0.07)],
    "JPKR":     [("JP", 0.65), ("KR", 0.35)],
    "ROW":      [("GB", 0.10), ("DE", 0.09), ("IN", 0.09), ("BR", 0.08), ("AU", 0.07),
                 ("KR", 0.07), ("MX", 0.06), ("SG", 0.05), ("NL", 0.05), ("CH", 0.05),
                 ("FR", 0.05), ("IT", 0.04), ("ES", 0.04), ("TW", 0.04), ("ID", 0.04), ("SA", 0.04), ("TR", 0.04)],
    "INTL":     [("CN", 0.22), ("JP", 0.10), ("DE", 0.09), ("GB", 0.08), ("FR", 0.06),
                 ("CA", 0.06), ("KR", 0.05), ("AU", 0.05), ("IN", 0.05), ("BR", 0.05),
                 ("IT", 0.04), ("MX", 0.04), ("NL", 0.04), ("TW", 0.04), ("CH", 0.03)],
}


# ── HTTP helpers ──────────────────────────────────────────────────────────────

# SEC permits ~10 requests/second. Pacing lives here rather than in each caller so that
# EVERY request is covered: the R-file scan loop used to sleep between its own iterations,
# which left the CIK-map and submissions fetches unpaced and put the scan exactly AT the
# ceiling rather than under it. 0.11s is ~9 req/s across the whole library.
_MIN_REQUEST_INTERVAL = 0.11
_last_request_at = 0.0


def _throttle() -> None:
    global _last_request_at
    wait = _MIN_REQUEST_INTERVAL - (time.monotonic() - _last_request_at)
    if wait > 0:
        time.sleep(wait)
    _last_request_at = time.monotonic()


def _get(url: str, timeout: int = 20) -> Optional[requests.Response]:
    try:
        headers = _headers()   # raises before throttling if the contact is unset
        _throttle()
        r = requests.get(url, headers=headers, timeout=timeout)
        if r.status_code == 404:
            return None
        # 403 means SEC rejected the agent or is throttling, NOT that the filing is absent.
        # Logged at warning, because at debug it was invisible and every call just returned
        # an empty result that read exactly like "this company discloses no geography".
        if r.status_code == 403:
            log.warning(
                'SEC returned 403 for %s. The User-Agent must carry a real contact address '
                '(currently %r) and requests are limited to ~10/s. See '
                'https://www.sec.gov/os/webmaster-faq#developers', url, USER_AGENT
            )
            return None
        r.raise_for_status()
        return r
    except UserAgentNotSet:
        raise
    except Exception as e:
        # Stays at debug: the R-file scan deliberately probes URLs that may not exist and
        # tolerates transient 503s, so these are expected control flow, not faults. Only the
        # 403 above is promoted, because that one means nothing will EVER succeed.
        log.debug('GET %s failed: %s', url, e)
        return None


# ── CIK + accession lookup ────────────────────────────────────────────────────

# Tickers that commonly disagree with SEC's company_tickers.json — either a
# post-corporate-action ticker change (BLL/WRK/RE/PARA/BK) or a case where SEC's own
# ticker file lists the filer under a different symbol than it actually trades under.
# under (MMC is listed as MRSH in SEC's data — not a real rename). Confirmed 2026-07-25.
_TICKER_CIK_ALIASES = {
    "BLL": "BALL",   # Ball Corporation
    "WRK": "SW",     # Smurfit Westrock
    "RE": "EG",      # Everest Group Ltd.
    "PARA": "PSKY",  # Paramount Skydance
    "BK": "BNY",     # Bank of New York Mellon
    "MMC": "MRSH",   # Marsh & McLennan — SEC ticker-file quirk, not a real rename
}


def _fetch_cik_map() -> dict[str, str]:
    """Return {TICKER: cik_10digit_padded}."""
    r = _get(SEC_TICKERS_URL, timeout=30)
    if not r:
        return {}
    result = {}
    for entry in r.json().values():
        ticker = entry.get("ticker", "").upper()
        cik = str(entry.get("cik_str", "")).zfill(10)
        if ticker:
            result[ticker] = cik
    return result


def _resolve_cik(symbol: str, cik_map: dict[str, str]) -> Optional[str]:
    """Look up a CIK for a ticker, falling back to _TICKER_CIK_ALIASES."""
    symbol = symbol.upper()
    return cik_map.get(symbol) or cik_map.get(_TICKER_CIK_ALIASES.get(symbol, ""))


def _latest_10k_accession(cik: str) -> Optional[tuple[str, int]]:
    """Return (accession_no_dashes, fiscal_year) for the most recent 10-K or 20-F, or None.
    20-F is the annual report form used by foreign private issuers (Shell, BP, TotalEnergies, etc.).

    fiscal_year comes from the submission's reportDate (the fiscal PERIOD END), not
    filingDate. A 10-K filed 2026-02-11 covers FY2025, so filingDate overstates the
    year by one for every calendar-year filer. Verified against all 32 tickers holding
    FY2026+ rows (2026-07-30): year(reportDate) matched the stored year for 31 of them,
    including LDOS's 52/53-week period ending 2026-01-02 — so period-end year, with no
    early-January rollback, is the convention this table already follows.
    """
    r = _get(SEC_SUBMISSIONS.format(cik=cik), timeout=30)
    if not r:
        return None
    subs = r.json()
    filings = subs.get("filings", {}).get("recent", {})
    forms   = filings.get("form", [])
    accns   = filings.get("accessionNumber", [])
    dates   = filings.get("filingDate", [])
    reports = filings.get("reportDate", [])
    for i, (form, accn, d) in enumerate(zip(forms, accns, dates)):
        if form in ("10-K", "20-F"):
            rdate = reports[i] if i < len(reports) else ""
            # Fall back to filingDate only when reportDate is absent/malformed; it is an
            # upper bound on the period, which is still safe as a ceiling.
            fy = int(rdate[:4]) if rdate[:4].isdigit() else int(d[:4])
            return accn.replace("-", ""), fy
    return None


# ── R-file scanner ────────────────────────────────────────────────────────────

# Every SEC R-file embeds a machine-readable note title right after the
# "IDEA: XBRL DOCUMENT v{version}" boilerplate — e.g. BAC's is "Securities
# Financing Agreements, Short-term Borrowings, Collateral and Restricted Cash",
# MCK's is "Income Taxes", AMT's genuine table is under "BUSINESS SEGMENTS -
# Summary of Geographic Information (Details)". This is a far more reliable
# page-level signal than trying to blacklist every non-revenue table SHAPE one
# at a time: a tax/collateral/lease/pension note can structurally look just
# like a geography table (country-like row labels + dollar figures) without
# being one. Confirmed live 2026-07-25: the geo_count/num_count heuristic alone
# picked BAC's collateral-pledged-by-security-type table (mistook "U.S.
# government and agency securities" / "Non-U.S. sovereign debt" for countries)
# and MCK's cash-taxes-paid-by-jurisdiction table, storing wildly wrong
# "revenue" figures (BAC $454.6B vs real ~$100B; MCK $1.2B vs real ~$360B).
_NOTE_TITLE_RE = re.compile(
    r"IDEA:\s*XBRL\s*DOCUMENT\s*v[\d.]+\s*(.+?)\s*(?:\d+\s*Months\s+Ended|As\s+of\s+|$)",
    re.I | re.S,
)
_TITLE_BLACKLIST_RE = re.compile(
    r"income\s+tax|securities\s+financing|collateral|short.?term\s+borrowing"
    r"|lease\b|pension|postretirement|retirement\s+(?:plan|benefit)"
    r"|debt\b|fair\s+value|related\s+part|stock.?based\s+compensation"
    r"|commitments?\s+and\s+contingenc|goodwill|subsequent\s+event"
    r"|derivative|investment\s+securities|earnings\s+per\s+share"
    r"|accumulated\s+other\s+comprehensive|redeemable|preferred\s+stock"
    r"|common\s+stock|stockholders.\s+equity|share.?based"
    # Bank/financial-company balance-sheet notes disclosed "U.S. offices" vs
    # "Non-U.S. offices" — same geo-grid shape as a real revenue table, but it's a
    # point-in-time ("As of December...") figure, not revenue. Confirmed on Goldman
    # Sachs (2026-07-26 P/S audit): its Deposits note ($389.9B US + $111.5B non-US
    # = $501.4B) got mistaken for total revenue (real GS revenue ~$53B, ~9.4x off).
    r"|deposits?\b|loans?\s+(?:and|&)\s+leases|regulatory\s+capital"
    # Pension/retirement notes often break U.S. vs non-U.S. trust assets out by
    # country too, and "employee benefit(s)" wasn't covered by the existing
    # pension/postretirement/retirement-plan terms. Confirmed on SPGI (2026-07-26
    # P/S audit): its "Employee Benefits - Narrative" note got mistaken for the
    # revenue table (real SPGI revenue ~$14.2B; the R-file yielded $179.4B).
    r"|employee\s+benefit"
    # Equity-method-investment notes (JVs, nonconsolidated affiliates) break out
    # the investee's carrying value by country too. Confirmed on GM (2026-07-27
    # P/S audit): its "Equity in Net Assets of Nonconsolidated Affiliates" note
    # (China JV stake) got mistaken for the revenue table — $29.2B vs real
    # GM revenue ~$187B, with the China JV wrongly dominating at 83.7%.
    r"|equity\s+(?:in\s+net\s+(?:assets|income)\s+of\s+)?(?:non)?consolidated\s+affiliate"
    r"|equity\s+method\s+invest",
    re.I,
)


def _note_title(html: str) -> str:
    """Extract the R-file's own embedded note title (e.g. 'Income Taxes',
    'Segment Information and Geographic Data') from the page's leading
    boilerplate. Returns '' if the expected marker isn't found. Must operate on
    RENDERED text — the raw HTML source has this boilerplate broken up across
    tags/comments, so matching html[:2000] directly against _NOTE_TITLE_RE
    silently never matches (confirmed live 2026-07-25: the title gate below
    was a no-op until this was switched to BeautifulSoup's extracted text)."""
    page_text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    m = _NOTE_TITLE_RE.search(page_text[:500])
    return m.group(1).strip() if m else ""


_ASSET_PAGE_SKIP_RE = re.compile(
    r"long.?lived\s+assets|schedule\s+of\s+long.?lived|noncurrent\s+assets"
    r"|LongLivedAssets|LongLivedAssetsByGeographic"
    r"|property.*plant.*equipment|total\s+long.?lived",
    re.I,
)
_ASSET_PAGE_SKIP_GEO_RE = re.compile(
    r"long.?lived\s+assets.*geographic|geographic.*long.?lived\s+assets"
    r"|long.?lived\s+assets.*by\s+(?:country|region|geographic)",
    re.I,
)

# Some filers (Visa, Mastercard) caption their "property/equipment/right-of-use
# assets by geography" table in prose immediately before or inside the same
# <table> — phrased many different ways ("The following table reflects...",
# "...are classified by major geographic areas as follows:") — never using the
# exact words "long-lived assets" the rest of this module checks for. Checking
# only a narrow caption-sentence shape is too fragile across filers; instead
# broaden the asset-term match itself (standalone "long.?lived" with no
# required trailing "assets", "ROU" as the common XBRL-viewer abbreviation for
# right-of-use, "property...equipment" without requiring "plant") and rely on
# _has_real_revenue_row (an actual revenue-labeled DATA ROW, not prose mentioning
# "revenue") to let genuine combined revenue+asset tables (e.g. ASML) through.
# Confirmed 2026-07-25 P/S-ratio audit (V 279x, MA 207x apparent P/S) — both
# filings narrate revenue *percentages* in prose within the same table as the
# real asset-by-geography schedule, with no actual revenue data row present.
_ASSET_CAPTION_ASSET_TERM_RE = re.compile(
    r"long.?lived|property[,\s]+(?:plant\s+(?:and|&)\s+equipment|and\s+equipment|equipment)"
    r"|right.of.use|\bROU\s+assets\b|noncurrent\s+assets",
    re.I,
)
# A table only counts as "really has revenue data" if some row's OWN label is a
# revenue total — not merely because the word "revenue" appears anywhere in the
# table (some filers narrate "Net revenue earned in the U.S. was ~39%..." in prose
# inside the very same combined table as a property/ROU-assets-by-geography
# schedule — e.g. Visa — which let that prose keyword override the asset-table
# skip and had the asset dollar values parsed as if they were revenue).
# Deliberately NOT reusing _TOTAL_LABEL_RE below — that one accepts bare "Total"
# (needed for its own total-value-lookup purpose), which would make ANY table
# with a plain "Total" row (e.g. MA's asset table: "United States | Other
# countries | Total") count as "has real revenue data" and reopen this exact bug.
# This regex requires an explicit revenue/sales word, not just "Total" alone.
_REVENUE_ROW_LABEL_RE = re.compile(
    r'^net\s+sales?$'
    r'|^net\s+revenues?$'
    r'|^net\s+operating\s+revenues?$'
    r'|^total\s+(?:net\s+)?(?:revenues?|sales|operating\s+revenues?)$'
    r'|^total\s+net\s+sales(?:\s+and\s+revenues?)?(?:\s*\(.*\))?$'
    r'|^total\s+revenues?\s+and\s+other\s+income(?:\s*\(.*\))?$'
    r'|^revenues?$'
    r'|^total\s+revenues?\s+net\s+of\s+interest\s+expense$'
    r'|^premiums?\s+earned$'
    r'|^net\s+premiums?\s+earned$',
    re.I,
)

# Max cell length when counting geo labels in a table. Compound iXBRL/HTML cells
# like "United States | Geographic Concentration Risk" exceed the old 40-char
# cap and caused TXN's R38 table to look empty (audit 2026-12-12).
_GEO_CELL_MAX_LEN = 120

_PIPE_NOISE_RE = re.compile(
    r"\|\s*(?:geographic\s+concentration\s+risk|concentration\s+risk"
    r"|product\s+and\s+service\s+benchmark).*$",
    re.I,
)


def _clean_geo_cell(cell: str) -> str:
    """Strip footnote noise and concentration-risk pipe suffixes before resolve."""
    cell = _PIPE_NOISE_RE.sub("", cell)
    cell = re.sub(r"\s+", " ", cell).strip()
    return cell


def _preceding_caption_text(table, max_chars: int = 500) -> str:
    """Text immediately before this table in document order (its likely caption),
    used to catch asset-vs-revenue disambiguation language that SEC filers
    sometimes place outside the <table> element rather than inside a cell."""
    chunks: list[str] = []
    total = 0
    for node in table.find_all_previous(string=True):
        s = node.strip()
        if not s:
            continue
        chunks.append(s)
        total += len(s)
        if total >= max_chars:
            break
    return " ".join(reversed(chunks))[-max_chars:]


def _has_real_revenue_row(table) -> bool:
    """True only if some row's first cell IS a revenue-total label (e.g. "Total
    operating revenues", "Net sales") — not just because the word 'revenue'
    appears somewhere in the table's flattened text."""
    for row in _parse_table_rows(table):
        if not row:
            continue
        label = _normalize_seg(row[0])
        if _REVENUE_ROW_LABEL_RE.match(label):
            return True
    return False


def _is_asset_table(table, table_text: str) -> bool:
    """True if this table (by its own cell text, prose inside it, or a caption
    paragraph immediately preceding it) identifies itself as an asset/property
    schedule rather than revenue."""
    if _ASSET_ONLY_RE_STANDALONE.search(table_text):
        return True
    if _ASSET_CAPTION_ASSET_TERM_RE.search(table_text):
        return True
    caption = _preceding_caption_text(table)
    return bool(_ASSET_CAPTION_ASSET_TERM_RE.search(caption))


_ASSET_ONLY_RE_STANDALONE = re.compile(
    r"long.?lived\s+assets|property.*plant.*equipment|total\s+assets"
    r"|capital\s+expenditure|right.of.use|operating\s+lease"
    # "PP&E" abbreviation wasn't covered by the spelled-out "property...plant...
    # equipment" pattern. Confirmed on MMM (2026-07-27 P/S audit): its "Net PP&E
    # by particular country" table (a fixed-assets note, US $4.97B / China-HK
    # $0.41B) got mistaken for the revenue table — 3M only discloses revenue by
    # business segment, never by country, so once this table is correctly
    # skipped the R-file should resolve to NO_DATA (real revenue ~$24.6B).
    r"|pp\s*&\s*e\b", re.I
)


def _r_file_has_geo(text: str) -> bool:
    """
    True only if a SINGLE table contains BOTH geo segment header cells AND revenue numbers.
    Prevents false positives where geo keywords/numbers appear in different tables.
    """
    # Page-level skip: this R-file's own note title says it's about something else
    # entirely (tax, collateral, leases, pensions, ...) — see _TITLE_BLACKLIST_RE.
    # Checked before any per-table structural heuristics since a title match is a
    # far more reliable signal than "looks like a geo grid" pattern-matching.
    if _TITLE_BLACKLIST_RE.search(_note_title(text)):
        return False
    # Page-level skip: long-lived-asset-only schedules have geo labels but no revenue.
    # Allow combined revenue+LLA pages (e.g. ASML: "Total net sales | Long-lived assets"
    # interleaved per geography). Only skip when there are NO revenue keywords on the page.
    if _ASSET_PAGE_SKIP_GEO_RE.search(text) and not _REVENUE_RE.search(text):
        return False
    soup = BeautifulSoup(text, "html.parser")
    page_text = soup.get_text(" ", strip=True)
    if _ASSET_PAGE_SKIP_GEO_RE.search(page_text) and not _REVENUE_RE.search(page_text):
        return False
    skip_norms = {"corporate", "total", "eliminations", "other", "worldwide"}
    for table in soup.find_all("table"):
        table_text = table.get_text(" ", strip=True)
        # Skip pure asset tables (by own text OR caption preceding the table — see
        # _is_asset_table); allow combined revenue+asset tables (e.g. ASML geo note
        # with interleaved "Total net sales | Long-lived assets" columns per year) —
        # but "combined" requires an actual revenue-labeled DATA ROW, not just the
        # word "revenue" appearing in narrative prose within the same table (Visa's
        # ROU-assets table narrates "Net revenue earned in the U.S. was ~39%..." with
        # no real revenue row, which used to defeat this skip — see _has_real_revenue_row).
        if _is_asset_table(table, table_text) and not _has_real_revenue_row(table):
            continue
        geo_count = 0
        num_count = 0
        for td in table.find_all(["td", "th"]):
            cell = _clean_geo_cell(td.get_text(" ", strip=True))
            if len(cell) <= _GEO_CELL_MAX_LEN and _resolve_seg(cell) is not None:
                if _normalize_seg(cell) not in skip_norms:
                    geo_count += 1
            # Accept integer-comma format (6,949) AND decimal format (613.6, 1,420.9)
            if re.match(r"^\$?\s*\(?\d{1,3}(?:,\d{3})*(?:\.\d+)?\)?$", cell) and (
                "," in cell or re.search(r"\d{3}", cell)
            ):
                num_count += 1
        if geo_count >= 2 and num_count >= 3:
            return True
    return False


_REVENUE_RE = re.compile(
    r'net\s+(operating\s+)?revenues?|net\s+sales?|total\s+(operating\s+)?revenues?'
    r'|total\s+revenues?\s+net\s+of\s+interest\s+expense',
    re.I,
)


def _find_geo_r_file(cik: str, accn: str, max_r: int = 200) -> Optional[str]:
    """
    Scan R1..R{max_r}.htm.  Priority order:
    1. Revenue-keyword files where pct_sum ∈ [90, 110] (full-company geo table), most segments first.
    2. Any valid file where pct_sum ∈ [90, 110], most segments first.
    3. Revenue-keyword files regardless of sum, largest total_rev first (last resort).
    4. Any valid file, largest total_rev first.

    pct_sum closeness to 100% is the primary signal: sub-segment tables (international-only,
    single-division) tend to sum to >110% or have wrong total_rev, while the correct
    full-company geographic breakdown sums close to 100%.

    When NO candidate is clean, tie-break on total_rev rather than seg_count/scan-order.
    Found live 2026-07-05 (GM): two non-clean single-segment tables existed in the same
    filing — a $29.2B "GM International" sub-segment table (China 83.7% of THAT
    sub-segment, misread as if it were company-wide) and the real $187.4B consolidated
    table (US 73.7%). Both resolved to exactly 1 segment, so the old "most segments,
    else first R-file found" tie-break picked whichever appeared first in R-file scan
    order — arbitrary, and it happened to pick the wrong one. A sub-segment/regional
    table can never legitimately report a larger total_rev than the whole company, so
    the largest total_rev among non-clean candidates is the safest available signal
    for "this is the closest thing to the full company table this filing discloses."
    """
    base_cik = str(int(cik))
    # (clean_sum: bool, seg_count: int, total_rev: float, html: str)
    candidates: list[tuple[bool, int, float, str]] = []
    _consecutive_misses = 0
    _MAX_CONSECUTIVE_MISSES = 40  # well past any real gap; bounds runtime for genuinely no-data filers
    for n in range(1, max_r + 1):
        url = SEC_R_FILE.format(cik=base_cik, accn=accn, n=n)
        r = _get(url, timeout=15)
        if r is None:
            # A missing/failed R-file here does NOT mean we've scanned past the end of
            # this filing's R-file range — R-file numbering has gaps (cover pages,
            # schedules that don't render), and _get() also returns None on a transient
            # timeout/rate-limit, not just a real 404. Stopping the whole scan on the
            # first miss silently drops any real geo table that happens to sit at a
            # higher R-number (confirmed on GOOGL, 2026-07-26 session; AES independently
            # hit the same failure mode with zero real gaps in its own R-file range —
            # i.e. this was firing on ordinary transient misses, not just genuine gaps).
            # Keep scanning past isolated misses, but give up after a long consecutive
            # run of them — that's a real sign we're past the filing's R-file range,
            # not a signal worth burning the full max_r budget chasing.
            _consecutive_misses += 1
            if _consecutive_misses >= _MAX_CONSECUTIVE_MISSES:
                break
            continue   # pacing is handled centrally in _get
        _consecutive_misses = 0
        if _r_file_has_geo(r.text):
            table = _find_geo_table(r.text)
            if table:
                result = _parse_geo_table(table, r.text)
                if result is not None:
                    segs = result.get("segments", [])
                    seg_count = len(segs)
                    pct_sum = sum(p for _, p in segs)
                    # seg_count >= 2 required: a single segment landing at ~100% is the
                    # classic sub-table artifact (its "total" and its one country came from
                    # the same narrow disclosure), not evidence of a full company-wide
                    # breakdown — see _build_result's dedup docstring. Treating it as
                    # "clean" let a malformed single-country match outrank a genuine
                    # (if incomplete-coverage) multi-country breakdown, e.g. ABT 2026-07-17.
                    clean = seg_count >= 2 and 90.0 <= pct_sum <= 110.0
                    candidates.append((clean, seg_count, result["total_revenue_usd"], r.text))

    if not candidates:
        return None

    def _best(pool: list[tuple[bool, int, float, str]]) -> str:
        clean_pool = [(cnt, total_rev, html) for clean, cnt, total_rev, html in pool if clean]
        if clean_pool:
            return max(clean_pool, key=lambda x: x[0])[2]
        return max(pool, key=lambda x: x[2])[3]

    rev_candidates = [(cl, cnt, tr, html) for cl, cnt, tr, html in candidates if _REVENUE_RE.search(html)]
    if rev_candidates:
        return _best(rev_candidates)
    return _best(candidates)


# ── Revenue parser ────────────────────────────────────────────────────────────

def _parse_usd(s: str) -> Optional[float]:
    """Parse '$178,353' or '178,353' → 178353000 (assumes millions)."""
    s = s.strip().replace("$", "").replace(",", "").replace("—", "").replace("(", "-").replace(")", "")
    if not s or s == "-" or s.lower() in ("n/a", "nm", "—"):
        return None
    try:
        return float(s) * 1_000_000  # EDGAR tables are in millions
    except ValueError:
        return None


# Matches a table row whose label is the geo table's (or a dimension member's own)
# revenue total — "Total operating revenues" (AMT) and "Total revenues net of
# interest expense" (AXP) added 2026-07 after both were missed by the original
# "total (revenues|net sales)" pattern, which doesn't allow an infix word.
_TOTAL_LABEL_RE = re.compile(
    r'^total(\s+(revenues?|net\s+revenues?|net\s+sales|sales|operating\s+revenues?))?$'
    r'|^total\s+revenues?\s+net\s+of\s+interest\s+expense$'
    r'|^revenues?$|^net\s+revenues?$|^worldwide$',
    re.I,
)


def _normalize_seg(label: str) -> str:
    """Strip footnote markers, extra whitespace, lowercase."""
    label = re.sub(r"\(\d+\)|\*|\†|\‡", "", label)
    label = re.sub(r"\s+", " ", label).strip().lower()
    return label


_SEG_MAP_BY_LEN = sorted(SEG_MAP.items(), key=lambda kv: -len(kv[0]))

# Some labels name two places and are still a single standard reporting bucket, so skipping
# them throws away correctly-scoped data. "Europe, the Middle East and Africa" resolves to
# {EUROPE, MEA} and IS the EMEA region; "U.S. and Canada" resolves to {US, CA} and IS North
# America. Keying on the resolved SET rather than the label text covers every punctuation
# variant at once ("&" vs "and", with or without the Oxford comma, "(EMEA)" suffixes), which
# an exact-match SEG_MAP entry cannot. Anything not listed here stays ambiguous and is skipped:
# these are combined subtotals, so they are stored as region rows, never split across countries.
_COMBINED_PLACE_SETS: dict[frozenset, str] = {
    frozenset({"EUROPE", "MEA"}):     "EMEA",
    frozenset({"US", "CA"}):          "NORTHAM",
    frozenset({"NORTHAM", "LATAM"}):  "AMERICAS",
}

# A bare "Other" row inside a table already identified as geographic IS the filer's
# residual bucket — the revenue it declined to attribute to any named place. SEG_MAP
# maps these to None as ignore-markers, which left partitions incomplete (e.g. MRSH).
# Storing the residual as ROW completes the partition without inventing a country.
# Nested "U.S. | Other" means other products within the U.S., not a geography.
_RESIDUAL_LABELS = {"other", "others", "all other"}


def _resolve_seg(label: str) -> Optional[str]:
    """
    Return ISO2 country code (e.g. "US"), or a region key (e.g. "AMERICAS",
    "EUROPE", "APAC" — present in REGION_SPLITS) for continent-level labels,
    or None to skip. Callers that need to store real data must branch on
    `code in REGION_SPLITS` to tell the two apart — see _build_result.

    REGION_SPLITS' per-country weights are NEVER used to fabricate a per-country
    split from a region-level disclosure (that was tried and reverted — see
    _build_result's docstring). They exist only as a registry of "these labels
    mean a continent, not a country" for this classification.
    """
    # Drop concentration-risk pipe noise before normalize/resolve (TXN-style cells).
    label = _clean_geo_cell(label)
    norm = _normalize_seg(label)
    # Nested "Parent | Child" labels reach here unsplit from some strategies (observed on
    # real filings 2026-07-30: "U.S. | Other", "Europe | Other Manufacturing"). Only the
    # child names the row's actual place — see _parse_vertical_fact_table, which already
    # splits this way. Resolving the whole string lets the parent win on key length and
    # files a child row under the parent's label ("U.S. & Canada | Canada" -> NORTHAM
    # instead of CA), so drop the parent here too.
    nested = "|" in norm
    if nested:
        norm = norm.rsplit("|", 1)[-1].strip()
    if not nested and norm in _RESIDUAL_LABELS:
        return "ROW"
    if norm in SEG_MAP:
        return SEG_MAP[norm]

    # Partial match: key must not be immediately surrounded by other letters.
    # "us" in "usd", "sg" in "segment", "in" in "instrument" must NOT match.
    # Scan longest keys first — a narrative sentence like "...generated outside
    # the united states" contains "united states" as a substring, but the
    # correct, more specific key is "outside the united states" (→ INTL, the
    # opposite meaning). Checking short generic keys first would always win
    # over long specific ones that happen to contain them, silently inverting
    # US/non-US disclosures. See ALL (Allstate) 2026-07-26 data-integrity find.
    #
    # Collect every non-overlapping match instead of returning the first. Returning
    # the longest single match attributed a COMBINED label to one of its members:
    # "U.S. and Canada" -> CA (canada is longer than u.s.), "United States and
    # Canada" -> US (the reverse, for the same arbitrary reason). Two disjoint
    # matches mean the label names two places, and there is no correct way to pick
    # one — so skip it. Absent data beats data filed under the wrong country
    # (2026-07-30 audit: MNST, MAR). Legitimate compound labels are handled by the
    # explicit SEG_MAP entries above, which are checked first.
    claimed: list[tuple[int, int]] = []
    values: list[Optional[str]] = []
    first_val: Optional[str] = None
    found = False
    for key, val in _SEG_MAP_BY_LEN:
        pat = r"(?<![a-zA-Z])" + re.escape(key) + r"(?![a-zA-Z])"
        for m in re.finditer(pat, norm):
            if any(m.start() < e and m.end() > s for s, e in claimed):
                continue  # nested inside a longer key already matched
            claimed.append((m.start(), m.end()))
            values.append(val)
            if not found:
                first_val, found = val, True
            break  # one span per key is enough

    if not found:
        return None
    # Only a label naming two or more REAL places is ambiguous. A None-valued key
    # ("other", "corporate") is an explicit ignore-marker, not a second place, so it
    # must not trigger the skip — nested labels like "U.S. | Other" and "Germany |
    # Other" have to keep resolving exactly as they did before.
    places = {v for v in values if v is not None}
    if len(places) > 1:
        combined = _COMBINED_PLACE_SETS.get(frozenset(places))
        if combined:
            log.info("_resolve_seg: %r names %s — a single %s bucket, storing as that region",
                     label, ", ".join(sorted(places)), combined)
            return combined
        log.warning("_resolve_seg: %r names %d places (%s) — skipping rather than "
                    "attributing a combined subtotal to one of them",
                    label, len(places), ", ".join(sorted(places)))
        return None
    # Single place (or none): fall back to the longest-key match, preserving the
    # original precedence exactly.
    return first_val


def _find_geo_table(html: str):
    """
    Return the BeautifulSoup table element with geo segment headers AND revenue numbers.
    Prefers the SHORTEST qualifying table — avoids outer wrapper tables that contain
    multiple years of nested sub-tables.
    """
    # Page-level pre-filter: skip entire R-files that are income-tax or securities notes.
    # "income tax" / "provision for taxes" often appears in the page heading (outside the
    # table element), so checking only table_text misses it.
    if re.search(
        r"income\s+tax\s+(?:provision|expense|benefit|payable)"
        r"|provision\s+for\s+income\s+taxes?"
        r"|deferred\s+income\s+taxes?"
        r"|income\s+taxes?\s+payable"
        r"|available.for.sale\s+securities"
        r"|unrealized\s+(?:gain|loss)\s+on\s+(?:investment|securit)",
        html[:8000], re.I,
    ):
        return None
    soup = BeautifulSoup(html, "html.parser")
    skip_norms = {"corporate", "total", "eliminations", "other", "worldwide"}
    candidates = []
    for i, table in enumerate(soup.find_all("table")):
        table_text = table.get_text(" ", strip=True)
        # Skip pure asset / tax / securities tables. Combined revenue+asset tables are
        # allowed (e.g. ASML geo note with interleaved "Total net sales | Long-lived assets").
        # _is_asset_table also checks the caption paragraph immediately before the table —
        # some filers (Visa, Mastercard) caption a property/equipment/ROU-assets-by-geography
        # table without ever using an asset keyword inside the table's own cells, which let
        # it get mistaken for the revenue table (see _ASSET_CAPTION_RE docstring).
        _has_asset = _is_asset_table(table, table_text)
        # "year ended" identifies revenue/flow tables; "June 30, 2025" alone is
        # balance-sheet (point-in-time). This matters when both a geographic revenue
        # table and a long-lived-assets table have identical row structure (US + Other
        # countries + Total) — we need to prefer the revenue table.
        #
        # But "year ended" alone doesn't distinguish revenue from OTHER flow metrics
        # in the same segment note (Depreciation and Amortization, Capital Expenditures,
        # Operating Income) — combined segment-reporting R-files stack one sub-table per
        # metric, all sharing "Year Ended December 31," column headers. Confirmed on GNRC
        # (2026-07-26 P/S audit): its "Depreciation and Amortization" sub-table (178 chars)
        # out-sorted the real "Net Sales by Segment" sub-table (286 chars) on shortest-text
        # tie-break, because both scored the same single-tier rev_priority via "year ended"
        # alone. Explicit revenue/sales wording must outrank a bare flow-table match, not
        # tie with it, or a same-tier length tie-break can pick the wrong metric.
        _has_explicit_rev_kw = re.search(
            r"net\s+sales?|net\s+revenues?|total\s+revenues?", table_text, re.I,
        )
        _has_other_metric_kw = re.search(
            r"depreciation\s+and\s+amortization|capital\s+expenditures?"
            r"|operating\s+income|operating\s+loss|interest\s+expense|interest\s+income"
            r"|gross\s+profit|gross\s+margin|net\s+income|net\s+loss\b",
            table_text, re.I,
        )
        _has_rev_kw = _has_explicit_rev_kw or (
            not _has_other_metric_kw and re.search(
                r"revenues?|year\s+ended|twelve\s+months\s+ended", table_text, re.I,
            )
        )
        # Override requires an actual revenue-labeled DATA ROW, not just the word
        # "revenue"/"year ended" appearing anywhere in the table's flattened text —
        # see _has_real_revenue_row docstring (Visa false-positive case).
        if _has_asset and not _has_real_revenue_row(table):
            continue
        if re.search(
            r"income\s+tax|provision\s+for\s+income|deferred\s+tax"
            r"|current\s+tax|tax\s+provision|income\s+before\s+tax"
            r"|valuation\s+allowance"
            r"|marketable\s+securities|available.for.sale|fair\s+value"
            r"|unrealized\s+(gain|loss)|treasury\s+securities|municipal\s+securities"
            r"|mortgage.backed|corporate\s+debt\s+securities"
            r"|debt\b.*\$\s*million|lease\s+liabilities|borrowing\s+facilit",
            table_text, re.I,
        ):
            continue
        geo_count = 0
        num_count = 0
        for td in table.find_all(["td", "th"]):
            cell = _clean_geo_cell(td.get_text(" ", strip=True))
            if len(cell) <= _GEO_CELL_MAX_LEN and _resolve_seg(cell) is not None:
                if _normalize_seg(cell) not in skip_norms:
                    geo_count += 1
            # Accept integer-comma format (6,949) AND decimal format (613.6, 1,420.9)
            if re.match(r"^\$?\s*\(?\d{1,3}(?:,\d{3})*(?:\.\d+)?\)?$", cell) and (
                "," in cell or re.search(r"\d{3}", cell)
            ):
                num_count += 1
        if geo_count >= 2 and num_count >= 3:
            text_len = len(table_text)
            # Sort key priority:
            #   1. Revenue/flow tables first (has "year ended" / "net revenues" / etc.)
            #      — distinguishes geographic revenue table from long-lived assets table
            #      when both have identical US + Other countries + Total structure
            #   2. Shortest text — innermost/most-specific sub-table wins over outer
            #      wrapper tables that accumulate geo cells from nested sub-tables
            #   3. Most geo cells — richer breakdown preferred when size is equal
            #   4. Document order (tiebreaker, prevents TypeError on Tag comparison)
            rev_priority = -int(bool(_has_rev_kw))   # -1 = revenue table, 0 = other
            candidates.append((rev_priority, text_len, -geo_count, i, table))
    if not candidates:
        return None
    candidates.sort()          # revenue tables first, then shortest, then most geo
    return candidates[0][4]


def _parse_table_rows(table) -> list[list[str]]:
    """Extract rows as list-of-cell-strings, dropping blank cells."""
    rows = []
    for tr in table.find_all("tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        if cells:
            rows.append(cells)
    return rows


def _parse_vertical_fact_table(table, unit_multiplier: int) -> list[tuple]:
    """
    Strategy 5 (last resort) — SEC "R-file" vertical fact-table layout.

    SEC's Financial Report viewer renders some XBRL geographic-revenue notes as
    one row-group per dimension member instead of the row-of-countries /
    column-of-values grid the other strategies expect: a `<tr class="rh">` row
    holds only the member's label (its value cells are blank), and the actual
    number appears 1-3 rows later under a *different* label ("Total operating
    revenues", "Total revenues net of interest expense", etc.) — label and
    value never share a row. class="rh"/"ro"/"re" is a standard convention
    across EDGAR viewer output (Arelle-generated), not company-specific.
    Confirmed on AMT (2026-07 audit): Canada/Australia/Bangladesh/Philippines/
    Ghana/etc. were only reachable this way — the older strategies all assume
    label and value are positionally adjacent.

    Nested "Parent | Child" labels are common (e.g. "U.S. & Canada | Canada").
    Only the child is a real country — the bare parent ("U.S. & Canada") is a
    rollup whose own value is the *combined* multi-country subtotal. A parent
    label is detected by checking whether it appears as a "Parent | ..." prefix
    on some other row in the same table; such rows are skipped entirely rather
    than resolved, to avoid attributing a multi-country subtotal to one country.
    """
    trs = table.find_all("tr")
    rh_labels: list[str] = []
    for tr in trs:
        if "rh" not in (tr.get("class") or []):
            continue
        cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        if cells:
            rh_labels.append(cells[0].strip())
    parent_prefixes = {
        lbl for lbl in rh_labels
        if any(other != lbl and other.startswith(lbl + " |") for other in rh_labels)
    }

    pairs: list[tuple] = []
    current_leaf: Optional[str] = None
    for tr in trs:
        cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        if not cells:
            continue
        if "rh" in (tr.get("class") or []):
            label = cells[0].strip()
            if label in parent_prefixes:
                current_leaf = None  # rollup row — its value is a multi-country subtotal
                continue
            leaf_text = label.rsplit("|", 1)[-1].strip() if "|" in label else label
            current_leaf = _resolve_seg(leaf_text)
            continue
        if current_leaf is None:
            continue
        # Value row: bare Total/Revenue labels, OR compound "Automotive net sales
        # and revenue" (GM R116). Skip asset / concentration rows in the same group.
        label_n = _normalize_seg(cells[0])
        if re.search(r"long.?lived|assets?\b|concentration\s+risk|pp\s*&\s*e\b", label_n):
            continue
        is_value = bool(
            _TOTAL_LABEL_RE.match(label_n)
            or _REVENUE_ROW_LABEL_RE.match(label_n)
            or re.search(r"(?:net\s+)?sales?\s+and\s+revenues?|(?:net\s+)?(?:operating\s+)?revenues?\b", label_n)
        )
        if not is_value:
            continue
        for cell in cells[1:]:
            m = re.search(r"\d{1,3}(?:,\d{3})*(?:\.\d+)?", cell)
            if m:
                v = float(m.group(0).replace(",", "")) * unit_multiplier
                if v > 0:
                    pairs.append((current_leaf, v))
                break
        current_leaf = None  # consume once per group — ignore later rows (e.g. assets held)
    return pairs


def _parse_geo_table(table, page_html: str = "", period_fy: Optional[int] = None) -> Optional[dict]:
    """
    Parse geographic revenue from a BeautifulSoup table element.

    Strategy 1 — structured header rows (most companies):
      Find the row listing segment names (Americas, Europe…), then find the
      Net sales / Revenue row and pair values positionally.

    Strategy 2 — country-level table (U.S. $X China $Y…):
      Use regex to extract (country, value) pairs directly from the text.
    """
    full_text = table.get_text(" ", strip=True)

    # Fiscal year — the most recent year mentioned in the table, but never later than
    # the filing's own fiscal period end (period_fy). Table text is not a reliable year
    # source on its own: a 10-K geo note can name years beyond the period it reports
    # (maturity schedules, guidance, subsequent events), and bare max() swallows them.
    # BWA's FY2025 10-K (period end 2025-12-31) stored a lone country row under FY2027
    # this way. Clamping matters more now that _upsert_revenue deletes fiscal_year <= fy:
    # an uncapped future year there would wipe every good year for the asset.
    # Years are still preferred over period_fy because the geo table occasionally lags
    # the filing period; period_fy is the ceiling and the fallback, not an override.
    years = [int(y) for y in re.findall(r"\b(202[0-9]|201[5-9])\b", full_text)]
    if period_fy:
        years = [y for y in years if y <= period_fy]
    fiscal_year = max(years) if years else (period_fy or 2024)

    # Detect reporting units from table text or surrounding page context.
    # Many filers (e.g. LULU, PWR) report in thousands; default is millions.
    # Search the full page (not just first 8000 chars) to catch footnotes at page bottom.
    unit_search = full_text + " " + page_html
    if re.search(
        r"in\s+thousands|thousands?\s+of\s+(?:U\.?S\.?\s+)?dollars?\b"
        r"|\(000s?\)|\(in\s+thousands\)|amounts?\s+in\s+thousands"
        r"|expressed\s+in\s+thousands",
        unit_search, re.I
    ):
        unit_multiplier = 1_000
    elif re.search(r"in\s+millions|millions?\s+of\s+(?:U\.?S\.?\s+)?dollars?\b", unit_search, re.I):
        unit_multiplier = 1_000_000
    else:
        # Neither unit is stated on this page — some XBRL viewer R-files only state
        # the unit once, on a different note. Fall back to the raw digit count: a
        # 7+ digit comma-formatted number (>= 1,000,000) can only be a thousands-
        # denominated figure — no company reports revenue in the quadrillions, which
        # is what a 7-digit "millions" figure would imply. Confirmed on GNRC
        # (2026-07-26 P/S audit): its segment note has no unit statement anywhere on
        # the page and defaulting to millions inflated real ~$4.3B revenue to $696.7B.
        _raw_nums = [int(n.replace(",", "")) for n in re.findall(r"(?<!\d)(\d{1,3}(?:,\d{3})+)(?!\d)", full_text)]
        unit_multiplier = 1_000 if any(n >= 1_000_000 for n in _raw_nums) else 1_000_000

    # Candidate total revenue numbers — used as fallback if no explicit Total row found.
    # Use greedy multi-group match so "11,102,600" captures the full number, not just "102,600".
    big_nums = [int(n.replace(",", "")) for n in re.findall(r"(?<!\d)(\d{1,3}(?:,\d{3})+)(?!\d)", full_text)]
    if not big_nums:
        return None

    # ── Explicit "Total revenues" row beats max(big_nums) ────────────────────
    # max(big_nums) can grab gross-trading or total-assets figures for complex
    # filers (energy traders, financial companies, real-estate).  An explicit
    # "Total revenues" / "Revenues" / "Worldwide" row in the same table is far
    # more reliable.  Take the first numeric value from its data columns.
    _total_from_row: Optional[float] = None
    _rev_col_idx: Optional[int] = None  # column index (1-based) where total_rev was found
    for _row in _parse_table_rows(table):
        if not _row:
            continue
        if _TOTAL_LABEL_RE.match(_normalize_seg(_row[0])):
            # NOTE: tried "keep scanning, last matching Total-row wins" (2026-07-26)
            # to fix ABT's nested product-category subtotals sharing the grand
            # total's exact "Total" label (picked a $4.2B subtotal instead of the
            # real ~$44.3B grand total). That regressed V (Visa) — a previously
            # solid NO_DATA (verified correct multiple times this session) started
            # returning a fabricated $15.75B/99.25%-US instead. Reverted: within
            # this function, missing data is a far safer failure mode than
            # silently wrong data, so stick with first-match, break immediately.
            # ABT's stacked-subtotal case remains a known, unresolved gap.
            for _j, _cell in enumerate(_row[1:], 1):
                # Malformed R-files sometimes collapse an entire note (headers + every
                # data row) into one giant cell whose own label happens to be a bare
                # "Revenue" (matches the label regex above). Regexing the first
                # comma-number out of that blob grabs an arbitrary sub-total instead of
                # the real total — a real total-value cell is a short formatted number
                # ("$ 17,126"), never a multi-sentence blob. Skip anything that long.
                if len(_cell) > 60:
                    continue
                _m = re.search(r'(\d{1,3}(?:,\d{3})+)', _cell)
                if _m:
                    _v = int(_m.group(1).replace(',', '')) * unit_multiplier
                    if 1_000_000_000 < _v < 800_000_000_000:  # $1B–$800B: above this is balance-sheet not revenue
                        _total_from_row = _v
                        _rev_col_idx = _j
                        break
            if _total_from_row:
                break

    # Apply same $800B cap to big_nums fallback — prevents balance-sheet totals (banks, IFRS
    # segment notes that include "Total assets" per geography) from being used as total_rev.
    _cap_raw = 800_000_000_000 // unit_multiplier
    _big_capped = [n for n in big_nums if n < _cap_raw]
    total_rev = _total_from_row if _total_from_row else (
        max(_big_capped) * unit_multiplier if _big_capped else max(big_nums) * unit_multiplier
    )

    # ── Strategy 1: find header row with segment names ──────────────────────
    rows = _parse_table_rows(table)
    header_row = None
    header_idx = -1
    for i, row in enumerate(rows):
        matches = sum(1 for cell in row if _resolve_seg(cell) is not None
                      and not (_normalize_seg(cell) in
                               {"corporate", "total", "eliminations", "other", "worldwide"}
                               or _normalize_seg(cell).startswith("total")))
        if matches >= 2:
            header_row = row
            header_idx = i
            break

    if header_row is not None:
        # Find Net sales / Revenue row after header
        netsales_row = None
        for row in rows[header_idx:]:
            if any(re.search(
                    r"^net.?sales(\s+to\b|\s+from\b|$)|^revenues?$|^net.?revenues?$"
                    r"|^total\s+(?:net\s+)?(?:revenues?|sales)",
                    c, re.I) for c in row):
                netsales_row = row
                break

        if netsales_row:
            # Extract ordered numeric values (skip label + lone "$" cells)
            skip_segs = {"corporate", "total", "eliminations", "other", "worldwide",
                         "total net sales"}
            values: list[float] = []
            for cell in netsales_row:
                m = re.search(r"(\d{1,3}(?:,\d{3})+)", cell)
                if m:
                    v = int(m.group(1).replace(",", "")) * unit_multiplier
                    if v > 100_000_000:
                        values.append(float(v))

            # Detect multi-year interleaving: colspan headers produce N values per
            # segment (e.g. 3 fiscal years → [A_Y1,A_Y2,A_Y3, B_Y1,B_Y2,B_Y3, …]).
            # Count resolvable geo segments in the header (skip Total/Corporate/etc.)
            # and use that to compute stride = len(values) // total_cols.
            expected_segs = sum(
                1 for seg in header_row
                if _resolve_seg(seg) is not None
                and _normalize_seg(seg) not in skip_segs
                and not _normalize_seg(seg).startswith("total")
            )
            total_cols = expected_segs + 1  # +1 accounts for the Total column
            if total_cols > 1 and len(values) > total_cols and len(values) % total_cols == 0:
                stride = len(values) // total_cols
                values = [values[i * stride] for i in range(total_cols)]

            pairs: list[tuple] = []
            val_idx = 0
            for seg_label in header_row:
                norm = _normalize_seg(seg_label)
                if norm in skip_segs or norm.startswith("total"):
                    val_idx += 1
                    continue
                resolved = _resolve_seg(seg_label)
                if resolved is None:
                    val_idx += 1
                    continue
                if val_idx < len(values):
                    pairs.append((resolved, values[val_idx]))
                val_idx += 1

            # Require >= 2 resolved segments — same guard as every other strategy.
            # A single "United States" with an inferred denominator (the old
            # `_total_from_row is not None` fallback) is almost always a partial table
            # where other country columns failed to resolve, not the company-wide
            # breakdown — it fabricated 100%-US results for AVGO, NFLX and others.
            # See 2026-07-20 data-integrity audit.
            if len(pairs) >= 2:
                return _build_result(pairs, total_rev, fiscal_year)

    # ── Strategy 3: row-major table (each segment is a row label) ───────────
    # For transposed tables: [North America | $X | $Y | $Z]
    # Strategy 1 requires segments in column headers; this handles the inverse.
    #
    # Use "first large number" per row. _rev_col_idx is intentionally NOT used here:
    # rows in the same table can have inconsistent column alignment when some rows
    # include a leading '$' separator and others don't (e.g. MSFT: "United States (a)"
    # has [$, 144546, $, 124704] while "Other countries" has [137178, 120418, 105171]).
    # Using _rev_col_idx=2 would grab FY2024 ($120.4B) for "Other countries" instead
    # of the correct FY2025 ($137.2B). "First number in the row" is more reliable
    # because EDGAR geographic tables always list the most-recent year first.
    _SKIP_S3 = {"corporate", "total", "eliminations", "other", "worldwide", "total net sales"}
    seg_pairs: list[tuple] = []
    for row in rows:
        if len(row) < 2:
            continue
        norm = _normalize_seg(row[0])
        if norm in _SKIP_S3 or norm.startswith("total"):
            continue
        resolved = _resolve_seg(row[0])
        if resolved is None:
            continue
        # First integer-comma number > $50M (decimal format also accepted for small markets)
        for cell in row[1:]:
            m = re.search(r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?)", cell)
            if m:
                v = float(m.group(1).replace(",", "")) * unit_multiplier
                if v > 50_000_000:
                    seg_pairs.append((resolved, float(v)))
                    break
    # Require >= 2 to avoid stopping _find_geo_r_file at a shallow table
    # (e.g. a single "United States" row in a footnote) before the real geo file.
    if len(seg_pairs) >= 2:
        result = _build_result(seg_pairs, total_rev, fiscal_year)
        if result:
            return result

    # ── Strategy 4: alternating name/values rows (XBRL detail viewer pattern) ──
    # Some XBRL viewers emit: [SegmentName] / [Descriptor] / [Net revenue | $X | $Y | $Z]
    # Strategy 3 skips the single-cell name rows; this handles them explicitly.
    _REV_LABEL_RE = re.compile(r"^net\s+(?:revenue|sales)|^revenues?$|^net\s+revenues?$", re.I)
    seg_pairs = []
    for i, row in enumerate(rows):
        if len(row) != 1:
            continue
        norm = _normalize_seg(row[0])
        if norm in _SKIP_S3 or norm.startswith("total"):
            continue
        resolved = _resolve_seg(row[0])
        if resolved is None:
            continue
        # Look ahead up to 3 rows for a revenue-values row
        for j in range(i + 1, min(i + 4, len(rows))):
            look = rows[j]
            if len(look) >= 2 and _REV_LABEL_RE.match(look[0]):
                for cell in look[1:]:
                    m = re.search(r"(\d{1,3}(?:,\d{3})+)", cell)
                    if m:
                        v = int(m.group(1).replace(",", "")) * unit_multiplier
                        if v > 50_000_000:
                            seg_pairs.append((resolved, float(v)))
                            break
                break
    if len(seg_pairs) >= 2:
        result = _build_result(seg_pairs, total_rev, fiscal_year)
        if result:
            return result

    # ── Strategy 2: country-level regex scan ────────────────────────────────
    country_re = re.compile(
        r"(U\.S\.|United\s+States|China|Japan|Germany|France|United\s+Kingdom|"
        r"Canada|Mexico|Brazil|India|Australia|South\s+Korea|Korea|Singapore|"
        r"Taiwan|Hong\s+Kong|Netherlands|Switzerland|Italy|Spain|Sweden|"
        r"Israel|Saudi\s+Arabia|UAE|International|Rest\s+of\s+World)"
        r"[\s\(\d\)]*(?:\$\s*)?(\d{1,3}(?:,\d{3})+)", re.IGNORECASE
    )
    raw: dict[str, float] = {}
    for m in country_re.finditer(full_text):
        seg = m.group(1).strip()
        val = int(m.group(2).replace(",", "")) * unit_multiplier
        if val > 50_000_000:
            norm = _normalize_seg(seg)
            if norm not in raw:
                raw[norm] = float(val)

    # Require >= 2 distinct segments (same guard as strategy 3).
    # A single-country match most likely hit a footnote, not the geo table.
    if len(raw) >= 2:
        pairs = [(_resolve_seg(seg), val) for seg, val in raw.items()
                 if _resolve_seg(seg) is not None]
        result = _build_result(pairs, total_rev, fiscal_year)
        if result:
            return result

    # ── Strategy 5 (last resort): vertical fact-table layout ─────────────────
    # Only reached when every positional strategy above found fewer than 2
    # resolvable segments. Same _build_result guards apply — a filing that
    # can't be confidently parsed this way still falls through to None/NO_DATA
    # rather than guessing.
    vft_pairs = _parse_vertical_fact_table(table, unit_multiplier)
    if len(vft_pairs) >= 2:
        result = _build_result(vft_pairs, total_rev, fiscal_year)
        if result:
            result["strategy"] = "vertical_fact_table"
            return result

    return None


def _build_result(pairs, total_rev: float, fiscal_year: int) -> Optional[dict]:
    """Convert (resolved_seg, value) pairs → standard result dict.

    Dedup rule (prevents sub-totals inflating percentages past 100%):
    - First occurrence wins; later duplicates for the same code are skipped.
      Handles "China Mainland" + "People's Republic of China" both mapping to CN.

    Region codes (AMERICAS/EMEA/APAC/ROW/INTL/etc., from REGION_SPLITS) are
    stored SEPARATELY as region_segments using their REAL disclosed value —
    never expanded into REGION_SPLITS' generic per-country weights to
    manufacture a fake country breakdown. That was tried and reverted
    (2026-07-26): allocating a region bucket across countries "for full
    coverage" reintroduced wrong-table/wrong-magnitude results (ACN and GS
    both came back ~9.5x overstated with a fabricated country tail neither
    company has ever disclosed). The distinction that matters: a company
    reporting real "Americas: $27.2B / Europe: $10.0B / APAC: $4.3B" (e.g.
    Salesforce, confirmed 2026-07-27) has genuinely disclosed geographic
    data, just at continent granularity — that's real data worth keeping,
    just not a country-level number.
    """
    country_vals: dict[str, float] = {}
    region_vals: dict[str, float] = {}
    for resolved, val in pairs:
        if not isinstance(resolved, str):
            continue
        if resolved in REGION_SPLITS:
            if resolved in region_vals:
                continue  # first-occurrence wins; skip duplicate
            region_vals[resolved] = val
        else:
            if resolved in country_vals:
                continue  # first-occurrence wins; skip duplicate
            country_vals[resolved] = val

    if not country_vals and not region_vals:
        _note_build_reject("labels_unresolved")
        return None
    # Reject zero-revenue filings — avoids division-by-zero in pct calculation
    if total_rev <= 0:
        _note_build_reject("unit_fail")
        return None
    seg_total = sum(country_vals.values()) + sum(region_vals.values())
    # Require ≥95% of the filing's same-period consolidated total. Never rescale a
    # partial extract to 100% by using sum(places) as the denominator; if the filing
    # only names some countries, derive Rest of World explicitly before calling here.
    if seg_total < total_rev * 0.95:
        log.debug("_build_result: rejecting — seg_total $%.2fB < 95%% of total_rev $%.2fB",
                  seg_total / 1e9, total_rev / 1e9)
        _note_build_reject("coverage_low")
        return None
    pct_coverage = round(seg_total / total_rev * 100, 1)
    segments = [
        (iso, round(val / total_rev * 100, 2))
        for iso, val in country_vals.items()
        if val / total_rev * 100 >= 0.1   # was 0.5 — keep small markets visible
    ]
    segments.sort(key=lambda x: -x[1])
    region_segments = [
        (code, round(val / total_rev * 100, 2))
        for code, val in region_vals.items()
        if val / total_rev * 100 >= 0.1
    ]
    region_segments.sort(key=lambda x: -x[1])
    # Hard cap: no public company has revenue above $1T. Values above this indicate
    # a unit-detection failure (e.g. filing reported in thousands but code used millions).
    if total_rev > 1_000_000_000_000:
        log.warning("_build_result: total_rev $%.2fT exceeds $1T cap — rejecting (unit mismatch?)",
                    total_rev / 1e12)
        _note_build_reject("unit_fail")
        return None

    # Country and region segments can describe the SAME revenue at two different
    # granularities, in which case storing both double-counts it. Confirmed on CTSH
    # (2026-07-28 audit): its FY2025 rows were a complete region partition
    # (North America 74.8 + Europe 19.0 + RoW 6.2 = 100%) PLUS a stray
    # "United Kingdom 9.1%" country row, so the page reported 109.1% of revenue.
    # A genuine mixed disclosure ("U.S. 40% / Europe 30% / Asia 30%") sums to ~100
    # and is left untouched; only keep one partition when the two together overshoot.
    _c_sum = sum(p for _, p in segments)
    _r_sum = sum(p for _, p in region_segments)
    if segments and region_segments and _c_sum + _r_sum > 105:
        if abs(_r_sum - 100) < abs(_c_sum - 100):
            log.warning("_build_result: dropping %d country segs (sum %.1f%%) — region "
                        "partition (sum %.1f%%) covers the same revenue",
                        len(segments), _c_sum, _r_sum)
            segments = []
        else:
            log.warning("_build_result: dropping %d region segs (sum %.1f%%) — country "
                        "partition (sum %.1f%%) covers the same revenue",
                        len(region_segments), _r_sum, _c_sum)
            region_segments = []
        seg_total = (sum(p for _, p in segments) + sum(p for _, p in region_segments)) / 100 * total_rev
        pct_coverage = round(seg_total / total_rev * 100, 1)
        # Re-apply the 95% coverage gate after dropping an overlapping partition.
        if seg_total < total_rev * 0.95:
            log.warning("_build_result: rejecting — only %.1f%% coverage left after dedup",
                        pct_coverage)
            _note_build_reject("coverage_low")
            return None

    # Sanity check: no individual segment can exceed 100%, and the total can't
    # meaningfully exceed 100% either. Tightened from 112 to 105 (2026-07-28 audit):
    # ALNY 110.6%, NVO 109.9%, LULU 107.3%, ETN 107.1% and SWKS 106.5% all sat live
    # in production under the old threshold — every one of them is a duplicated
    # subtotal row, not rounding drift. 5% of slack is far more than the <0.5% that
    # rounding 35 two-decimal percentages can produce.
    _all_pct = [p for _, p in segments] + [p for _, p in region_segments]
    if _all_pct and (max(_all_pct) > 100.5 or sum(_all_pct) > 105):
        log.warning("_build_result: rejecting — segment pct sum %.1f%% (max single %.1f%%)",
                    sum(_all_pct), max(_all_pct))
        _note_build_reject("sum_over")
        return None
    return {
        "fiscal_year": fiscal_year,
        "total_revenue_usd": total_rev,
        "segments": segments,
        "region_segments": region_segments,
        "pct_coverage": pct_coverage,
    }


# ── Main per-ticker function ──────────────────────────────────────────────────

# Last _build_result rejection reason for the current thread (item 3).
_last_build_reject: Optional[str] = None


def _note_build_reject(reason: str) -> None:
    global _last_build_reject
    _last_build_reject = reason


def _parse_html_candidate(html: str, period_fy: Optional[int]) -> Optional[dict]:
    """Parse one R-file HTML blob into a geo result, or None."""
    table = _find_geo_table(html)
    if not table:
        return None
    return _parse_geo_table(table, html, period_fy)


def _find_geo_from_named_r_files(
    cik: str, accn: str, r_names: list[str], period_fy: Optional[int],
) -> Optional[dict]:
    """Fetch named R-files (e.g. from FilingSummary) and return the best parse."""
    base_cik = str(int(cik))
    # (clean, seg_count, total_rev, data)
    candidates: list[tuple[bool, int, float, dict]] = []
    for name in r_names:
        n = name.strip()
        if not n.upper().startswith("R") or not n.lower().endswith(".htm"):
            continue
        url = f"https://www.sec.gov/Archives/edgar/data/{base_cik}/{accn}/{n}"
        r = _get(url, timeout=15)
        if r is None:
            continue
        if not _r_file_has_geo(r.text):
            continue
        data = _parse_html_candidate(r.text, period_fy)
        if not data:
            continue
        segs = data.get("segments", []) + data.get("region_segments", [])
        seg_count = len(segs)
        pct_sum = sum(p for _, p in segs)
        clean = seg_count >= 2 and 90.0 <= pct_sum <= 110.0
        candidates.append((clean, seg_count, data["total_revenue_usd"], data))
    if not candidates:
        return None
    clean_pool = [c for c in candidates if c[0]]
    pool = clean_pool or candidates
    best = max(pool, key=lambda x: (x[1], x[2]))
    return best[3]


def _fetch_geo_revenue(cik: str, ticker: str) -> Optional[dict]:
    """Return parsed geographic revenue dict or None.

    Path order (0.2.0): XBRL instance → FilingSummary-targeted R-files → blind R scan.
    Sets thread-local FetchOutcome via _outcomes for rejection auditing.
    """
    from . import _outcomes as outcomes
    from . import _filing_summary as filing_summary
    from . import _xbrl as xbrl

    global _last_build_reject
    _last_build_reject = None

    def _finish(
        data: Optional[dict],
        reason: str,
        *,
        source: Optional[str] = None,
        accn: Optional[str] = None,
        detail: Optional[str] = None,
    ) -> Optional[dict]:
        if data is not None:
            reason = outcomes.OK
            if source and "source" not in data:
                data = {**data, "source": source}
        outcomes.set_last_outcome(outcomes.FetchOutcome(
            ticker=ticker,
            reason=reason,
            data=data,
            source=source if data else None,
            cik=cik,
            accession=accn,
            detail=detail,
        ))
        return data

    filing = _latest_10k_accession(cik)
    time.sleep(0.2)
    if not filing:
        return _finish(None, outcomes.NO_FILING, detail="no 10-K/20-F in filings.recent")
    accn, period_fy = filing

    # 1) XBRL primary
    try:
        xbrl_data, xbrl_source = xbrl.parse_geo_revenue(cik, accn, period_fy)
    except Exception as exc:  # noqa: BLE001 — never let XBRL kill the HTML fallback
        log.warning("%s: XBRL path error: %s", ticker, exc)
        xbrl_data, xbrl_source = None, None
    if xbrl_data:
        return _finish(xbrl_data, outcomes.OK, source=xbrl_source or "xbrl_geo", accn=accn)

    # 2) FilingSummary-targeted HTML
    summary_hit = False
    try:
        r_names = filing_summary.geo_r_files(cik, accn)
    except Exception as exc:  # noqa: BLE001
        log.warning("%s: FilingSummary path error: %s", ticker, exc)
        r_names = []
    if r_names:
        summary_hit = True
        data = _find_geo_from_named_r_files(cik, accn, r_names, period_fy)
        if data:
            return _finish(data, outcomes.OK, source="html_summary", accn=accn)

    # 3) Blind R-file scan (legacy). Set EDGAR_GEO_SKIP_BLIND=1 for bulk sweeps.
    skip_blind = os.environ.get("EDGAR_GEO_SKIP_BLIND", "").strip().lower() in ("1", "true", "yes")
    if not skip_blind:
        html = _find_geo_r_file(cik, accn)
        if html:
            data = _parse_html_candidate(html, period_fy)
            if data:
                return _finish(data, outcomes.OK, source="html_blind", accn=accn)
            reject = _last_build_reject or outcomes.PARSE_EMPTY
            return _finish(None, reject, accn=accn, detail="blind R-file found but parse failed")

    if summary_hit:
        reject = _last_build_reject or outcomes.PARSE_EMPTY
        return _finish(
            None, reject, accn=accn,
            detail=f"FilingSummary named {len(r_names)} reports; none parsed",
        )
    return _finish(None, outcomes.NO_GEO_REPORT, accn=accn, detail="no geo R-file")

