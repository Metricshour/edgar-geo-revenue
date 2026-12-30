---
title: edgar-geo-revenue: SEC geographic revenue extractor
description: Project home for the open-source extractor that resolves revenue-by-country from SEC EDGAR 10-K, 20-F and 40-F filings to ISO codes, covering 583 tickers and 29,473 rows.
---

<!-- Schema.org SoftwareSourceCode + SoftwareApplication for rich results.
     softwareVersion must stay in lockstep with pyproject.toml. -->
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": ["SoftwareSourceCode", "SoftwareApplication"],
  "name": "edgar-geo-revenue",
  "alternateName": "EDGAR geographic revenue extractor",
  "description": "Project home for the open-source extractor that resolves geographic revenue breakdowns from SEC EDGAR 10-K, 20-F and 40-F filings to ISO country codes. Encodes table-selection and label-resolution rules from a production audit of 463 SEC filers.",
  "url": "https://metricshour.github.io/edgar-geo-revenue/",
  "codeRepository": "https://github.com/Metricshour/edgar-geo-revenue",
  "downloadUrl": "https://pypi.org/project/edgar-geo-revenue/",
  "installUrl": "https://pypi.org/project/edgar-geo-revenue/",
  "softwareVersion": "0.2.19",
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
  "keywords": "SEC EDGAR, geographic revenue, 10-K, 20-F, XBRL, revenue by country, financial data extraction, Python"
}
</script>

**A Python tool for geographic revenue from SEC EDGAR.**

Give it a ticker. Get the revenue-by-country split the company actually disclosed in its
10-K or 20-F, resolved to ISO country codes. No API key, no account, no database. Two dependencies:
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
**[edgar-geo-revenue on PyPI](https://pypi.org/project/edgar-geo-revenue/)** ·
**[File an issue](https://github.com/Metricshour/edgar-geo-revenue/issues/new)** ·
**[Open a PR](https://github.com/Metricshour/edgar-geo-revenue/pulls)**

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
# For typed reject reasons (coverage audits):
# outcome = egr.fetch_geo_revenue_with_outcome("MSFT")
# outcome.reason, outcome.source, outcome.data
```

As of **0.2.x** the fetch path tries XBRL instance facts first, then
FilingSummary-targeted HTML R-files, then the legacy blind R-file scan.
**0.2.1** uses the undimensioned consolidated XBRL total and requires ≥95%
geography coverage (no rescaling partial extracts to 100%).

See [`examples/`](https://github.com/Metricshour/edgar-geo-revenue/tree/main/examples) for a multi-ticker walkthrough.

### What you get back

| Field | Meaning |
|---|---|
| `fiscal_year` | Fiscal year from the filing's own period metadata |
| `total_revenue_usd` | Total revenue for that year, USD |
| `segments` | `[[ISO2, percent], …]` country-level rows |
| `region_segments` | `[[REGION, percent], …]` region-level rows |
| `pct_coverage` | Share of total revenue the rows account for |

`None` means no geographic disclosure was found. That is normal.

---

## Why it is not a simple scrape

Four things break naive parsers:

- XBRL geo tags are often empty even when the HTML note discloses a split, so XBRL-only tools report "no data" for companies that disclosed one.
- The note can sit in any R-file (`R*.htm`), so stopping the scan early misses it.
- Labels are free-form: "U.S.", "US and Canada", "EMEA", "Greater China", "Rest of world".
- Neighbour tables (assets, deposits, pensions by geography) share the same row labels.

The rules here come from a production audit of 463 SEC filers. 262 had a usable geographic disclosure. The rest mostly do not disclose one at all.

---

## What it will not do

- Split a region into country estimates. "Europe: 30%" stays a region row.
- Guess the "Total" row. The denominator comes from the filing's own revenue figure.
- Rescale a partition that does not add up. 109% means overlapping subtotals, so it is rejected with a logged reason.
- Stop the R-file scan on the first miss.

Place labels resolve on the set of places, not the exact string:
`{EUROPE, MEA}` is EMEA, `{US, CA}` is North America.

---

## SEC rules

Set a real contact before use. The SEC requires it and blocks requests without one, and a missing contact raises `UserAgentNotSet`. Requests are paced under the SEC's roughly 10 per second limit. Filing content is public domain as a US government work. This tool is MIT-licensed and is not affiliated with or endorsed by the SEC.

---

## Contribute

Wrong numbers are worse than missing ones. Useful reports:

1. **False positives**: assets, deposits, or pensions tables mistaken for revenue
2. **Missed notes**: filer discloses geo revenue, tool returns `None`
3. **Label gaps**: a place string that should resolve to a known ISO/region and does not
4. **Bad rejects**: a valid split thrown out, or an invalid one kept

Open a [GitHub issue](https://github.com/Metricshour/edgar-geo-revenue/issues) with ticker,
filing period, and what you expected vs what you got. A minimal failing example beats a vague report. PRs that add a regression case alongside the fix land fastest.

**[Browse issues](https://github.com/Metricshour/edgar-geo-revenue/issues)** ·
**[New issue](https://github.com/Metricshour/edgar-geo-revenue/issues/new)** ·
**[Open pull requests](https://github.com/Metricshour/edgar-geo-revenue/pulls)** ·
**[Source code on GitHub](https://github.com/Metricshour/edgar-geo-revenue)**

---

## Live data

This extractor is the layer behind [MetricsHour trade and markets intelligence](https://metricshour.com/). For the parsed dataset as CSV downloads rather than running the parser: [MetricsHour geographic revenue data and methodology](https://metricshour.com/research/datasets/geo-revenue/) (**583** tickers (581 distinct CIKs), **29,473** rows, FY2016–FY2026: 546 file Form 10-K, 31 file Form 20-F, and 6 file Form 40-F; last updated 29 December 2026). Also on [SEC geo-revenue dataset on Kaggle](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows) and [archived geo-revenue dataset on Zenodo](https://doi.org/10.5281/zenodo.24744818) (concept DOI 10.5281/zenodo.24744818).

Release 29 Dec 2026: Data correction and provenance columns: 353 native-currency segment lines repaired to USD amounts using period-end foreign exchange rates, with the filing currency retained on each line. Counts unchanged at 583 tickers (581 distinct CIKs) and 29,473 rows (20,062 geographic revenue, 6,312 segment, 3,099 long-lived assets; 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers at latest published year), fiscal years 2016 to 2026, median depth 10 years per ticker. The lines CSV adds amount_currency, filing_currency, source, licence and dataset_updated_at columns, and the directory CSV adds dataset_updated_at, total_revenue_currency, filing_currency, source and licence columns. Amounts are USD, with amount_currency USD on every line. Labels are as filed. Last updated 2026-12-29. MIT. Source: SEC EDGAR.
