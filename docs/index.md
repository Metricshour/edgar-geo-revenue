---
title: edgar-geo-revenue — SEC geographic revenue extractor
description: Python tool that pulls revenue-by-country from SEC EDGAR 10-K filings, resolved to ISO codes. Built on a 463-filer production audit.
---

<!-- Schema.org SoftwareSourceCode + SoftwareApplication for rich results.
     softwareVersion must stay in lockstep with pyproject.toml. -->
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": ["SoftwareSourceCode", "SoftwareApplication"],
  "name": "edgar-geo-revenue",
  "alternateName": "EDGAR geographic revenue extractor",
  "description": "Python tool that extracts geographic revenue breakdowns from SEC EDGAR 10-K filings and resolves them to ISO country codes. Encodes table-selection and label-resolution rules from a production audit of 463 SEC filers.",
  "url": "https://metricshour.github.io/edgar-geo-revenue/",
  "codeRepository": "https://github.com/Metricshour/edgar-geo-revenue",
  "downloadUrl": "https://pypi.org/project/edgar-geo-revenue/",
  "installUrl": "https://pypi.org/project/edgar-geo-revenue/",
  "softwareVersion": "0.1.1",
  "applicationCategory": "FinanceApplication",
  "operatingSystem": "OS Independent",
  "programmingLanguage": "Python",
  "runtimePlatform": "Python 3.10+",
  "license": "https://opensource.org/licenses/MIT",
  "isAccessibleForFree": true,
  "offers": { "@type": "Offer", "price": "0", "priceCurrency": "USD" },
  "author": {
    "@type": "Organization",
    "name": "MetricsHour",
    "url": "https://metricshour.com/"
  },
  "keywords": "SEC EDGAR, geographic revenue, 10-K, XBRL, revenue by country, financial data extraction, Python"
}
</script>

# edgar-geo-revenue

**A Python tool for geographic revenue from SEC EDGAR.**

Give it a ticker. Get the revenue-by-country split the company actually disclosed in its
10-K — resolved to ISO country codes. No API key, no account, no database. Two dependencies:
`requests` and `beautifulsoup4`.

```python
import edgar_geo_revenue as egr

egr.set_user_agent("Your Name your@email.com")   # SEC requires a real contact
egr.fetch_geo_revenue("AAPL")
# {'fiscal_year': 2026, 'total_revenue_usd': 478834000000,
#  'segments': [('US', 35.03), ('CN', 17.2)],
#  'region_segments': [('INTL', 47.76)], 'pct_coverage': 100.0}
```

**[Install & code →](https://github.com/Metricshour/edgar-geo-revenue)** ·
**[PyPI](https://pypi.org/project/edgar-geo-revenue/)** ·
**[File an issue](https://github.com/Metricshour/edgar-geo-revenue/issues/new)** ·
**[Open a PR](https://github.com/Metricshour/edgar-geo-revenue/pulls)**

---

## Why this tool exists

Fetching a 10-K is easy. **Finding the geographic revenue note and reading it correctly is not.**

| Reality in EDGAR | What breaks naive parsers |
|---|---|
| XBRL geo tags are incomplete | XBRL-only tools return “no data” when the HTML note clearly discloses a split |
| Note sits in an arbitrary `R*.htm` | Stopping the scan early misses the table entirely |
| Labels are free-form | “U.S.”, “US and Canada”, “EMEA”, “Greater China”, “Rest of world”… |
| Neighbour tables look identical | Assets / deposits / pensions by geography share the same row labels |

The selection and resolution rules here survived a production audit of **463 SEC filers**.
**262** had a usable geographic disclosure. Much of the rest genuinely do not disclose one —
that is a valid result, not a tool failure.

---

## Install

```bash
pip install edgar-geo-revenue
# or from source:
git clone https://github.com/Metricshour/edgar-geo-revenue.git
cd edgar-geo-revenue && pip install -e .
```

```python
import edgar_geo_revenue as egr
egr.set_user_agent("YourApp your@email.com")
# or: export EDGAR_GEO_USER_AGENT="YourApp your@email.com"

result = egr.fetch_geo_revenue("MSFT")
```

See [`examples/`](https://github.com/Metricshour/edgar-geo-revenue/tree/main/examples) for a multi-ticker walkthrough.

### What you get back

| Field | Meaning |
|---|---|
| `fiscal_year` | Fiscal year from the filing’s own period metadata |
| `total_revenue_usd` | Total revenue for that year, USD |
| `segments` | `[[ISO2, percent], …]` country-level rows |
| `region_segments` | `[[REGION, percent], …]` genuinely region-level rows |
| `pct_coverage` | Share of total revenue the rows account for |

`None` means no geographic disclosure was found — normal, not an error.

---

## What it deliberately refuses to do

Each of these looked reasonable, shipped wrong numbers in production, and was removed:

- **Never splits a region into per-country estimates.** “Europe: 30%” stays a region row.
  GDP weights fabricate figures the filer never reported.
- **Never guesses the “Total” row.** Denominator comes from the filing’s own revenue figure.
- **Never rescales a partition that does not add up.** 109% means overlapping subtotals, not a
  partition — rejected with a logged reason instead of forced to 100%.
- **Never stops the R-file scan on the first miss**, which truncates search before the note.

Combined place labels resolve on the **set** of places, not the string:
`{EUROPE, MEA}` → EMEA, `{US, CA}` → North America, across punctuation variants.

---

## SEC fair-access compliance

Built to stay inside the
[SEC fair-access rules for automated tools](https://www.sec.gov/os/webmaster-faq#developers):

- **Real contact required** — no default User-Agent; missing contact raises `UserAgentNotSet`
- **Throttled under SEC’s ~10 req/s** — paced centrally at ~9 req/s
- **Public endpoints only** — tickers, submissions API, filing R-files
- **No redistributed EDGAR bulk** — returns what the filer disclosed
- **403s are logged, never swallowed** — a block is never mistaken for “no geo disclosure”

Filing content is public domain as a US government work. This tool is MIT-licensed and is
not affiliated with or endorsed by the SEC.

---

## Contribute

Wrong geographic numbers are worse than missing ones. Help keep the tool honest.

**Highest-value contributions**

1. **False positives** — assets, deposits, or pensions tables mistaken for revenue  
2. **Missed notes** — filer discloses geo revenue, tool returns `None`  
3. **Label gaps** — a place string that should resolve to a known ISO/region and does not  
4. **Partition rejects** — cases where a valid split is thrown out, or an invalid one is kept  

**How to ship a fix**

1. Open an [issue](https://github.com/Metricshour/edgar-geo-revenue/issues) with ticker,
   filing period, and what you expected vs what you got  
2. Prefer a minimal failing example over a vague report  
3. PRs that add a regression case alongside the fix land fastest  

**[Browse issues](https://github.com/Metricshour/edgar-geo-revenue/issues)** ·
**[New issue](https://github.com/Metricshour/edgar-geo-revenue/issues/new)** ·
**[Pull requests](https://github.com/Metricshour/edgar-geo-revenue/pulls)** ·
**[Source](https://github.com/Metricshour/edgar-geo-revenue)**

---

## Live data (optional)

This extractor is the layer behind [MetricsHour](https://metricshour.com/). For the parsed dataset as CSV downloads rather than running the parser: [MetricsHour geographic revenue datasets](https://metricshour.com/research/datasets/geo-revenue/). To screen 353 stocks by where they earn revenue, use the [MetricsHour screener](https://metricshour.com/screener/).
