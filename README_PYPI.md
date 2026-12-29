<!-- PyPI long description. Keep in sync with README.md except the MetricsHour anchor in "Where this comes from", which is unique per mirror. All contextual anchors in this file are PyPI-specific. -->
# edgar-geo-revenue

[![Software DOI badge on the Python package page](https://zenodo.org/badge/DOI/10.5281/zenodo.22279716.svg)](https://doi.org/10.5281/zenodo.22279716)
[![PyPI release badge for edgar-geo-revenue](https://img.shields.io/pypi/v/edgar-geo-revenue.svg)](https://pypi.org/project/edgar-geo-revenue/)
[![Container image badge linked from PyPI](https://img.shields.io/docker/v/metricshur/edgar-geo-revenue?label=docker&logo=docker)](https://hub.docker.com/r/metricshur/edgar-geo-revenue/)

Extract **geographic revenue breakdowns** from SEC EDGAR 10-K and 20-F filings. Give it a ticker, get
back the revenue-by-country split the company actually disclosed.

```python
import edgar_geo_revenue as egr

egr.set_user_agent("Your Name your@email.com")   # SEC requires a real contact

egr.fetch_geo_revenue("AAPL")
# {'fiscal_year': 2026,
#  'total_revenue_usd': 478834000000,
#  'segments': [('US', 35.03), ('CN', 17.2)],
#  'region_segments': [('INTL', 47.76)],
#  'pct_coverage': 100.0}
```

No database, no API key, no account. Two dependencies: `requests` and `beautifulsoup4`.

## Why it is not a simple scrape

Fetching the filing is the easy part. Four things break naive parsers:

- **The XBRL geographic tags are incomplete.** Plenty of filers disclose a geographic split
  in the rendered financial-statement pages while tagging little or nothing usable, so an
  XBRL-only approach silently reports "no data" for companies that clearly disclosed one.
- **The table is in an unpredictable R-file.** The rendered filing is split into `R1.htm`,
  `R2.htm` … `R200.htm`, and the geographic note can be anywhere in that range.
- **Label vocabulary is unbounded.** "United States", "U.S.", "US and Canada", "Europe, the
  Middle East and Africa (EMEA)", "Non-US", "Greater China", "Rest of world", with or
  without footnote markers, Oxford commas, ampersands, and parenthetical abbreviations.
- **Neighbouring tables look almost identical.** Long-lived assets by geography, deposits by
  geography, and pension assets by geography all sit near the revenue note and share its
  row labels.

The rules here come from a production audit of **463 SEC filers**. Of those, **262 had a usable geographic disclosure**; a large share of the remainder genuinely do not disclose one, which is a legitimate result rather than a parser failure. The published MetricsHour dataset now covers **583** tickers (581 distinct CIKs) (**29,473** rows, FY2016–FY2026): 546 file Form 10-K, 31 file Form 20-F, and 6 file Form 40-F. Last updated 29 December 2026. MIT. Source: SEC EDGAR.

## What it returns

| Field | Meaning |
|---|---|
| `fiscal_year` | Fiscal year the figures belong to, from the filing's own period metadata |
| `total_revenue_usd` | Total revenue for that year, in USD |
| `segments` | `[[ISO2, percent], …]`: resolved **country**-level rows |
| `region_segments` | `[[REGION, percent], …]`: rows that are genuinely region-level |
| `pct_coverage` | How much of total revenue the returned rows account for |

`None` means no geographic disclosure was found. That is a normal outcome.

For coverage audits, use `fetch_geo_revenue_with_outcome`: it always returns a
`FetchOutcome` with a stable reason code (`ok`, `no_filing`, `no_geo_report`,
`coverage_low`, `labels_unresolved`, …) and a `source` (`xbrl_geo`,
`xbrl_segment`, `html_summary`, `html_blind`).

## How 0.2.x finds the note

Fetch order (first success wins):

1. **XBRL instance**: dimensional facts on `StatementGeographicalAxis` /
   `GeographicDistributionAxis` (and place-like business-segment members as a
   separate `xbrl_segment` source).
2. **FilingSummary.xml**: fetch only R-files whose short names look like
   geographic / revenue-disaggregation reports, instead of walking R1…R200.
3. **Blind HTML R-scan**: legacy fallback when the summary has no geo hit.

Label fixes in 0.2.0: broader revenue-row regex (for example GM’s
“Total net sales and revenue”), pipe-suffix stripping and a higher cell-length
cap (TXN-style compound cells), expanded `SEG_MAP` (Foreign / Outside U.S. /
territories / region vocabulary), and bare `Other` → residual `ROW` when it
completes a partition.

**0.2.1:** XBRL totals use the undimensioned consolidated revenue figure (never
`sum(places)`, which rescaled partial extracts to 100%). Geography lines must
cover ≥**95%** of that consolidated total or the result is rejected as
`coverage_low`.

**0.2.3:** metadata refresh for 410 companies and 9,605 rows.

**0.2.4:** metadata refresh for 410 companies; published dataset now **9,919** rows after comparative backfill
(393 Form 10-K filers, 17 Form 20-F filers). No parser behaviour change.

**0.2.5:** PyPI metadata refresh: README/project URLs cite **410 / 9,919** and canonical Kaggle `sec-edgar-10k-20f-geo-rows`. No parser behaviour change.

**0.2.6:** PyPI metadata republish: summary **410 / 9,919**, Kaggle project URL `sec-edgar-10k-20f-geo-rows` (0.2.5 wheel still pointed at deleted `geo-lines` slug / 9,917 summary). No parser behaviour change.

**0.2.7:** PyPI metadata republish: unique MetricsHour.com anchor texts vs Kaggle/HF/Docker mirrors. No parser behaviour change.

**0.2.8:** PyPI metadata republish: GitHub and PyPI READMEs split so each mirror carries its own unique MetricsHour anchor text. No parser behaviour change.

**0.2.9:** PyPI metadata republish: PyPI-only anchor texts distinct from the Docker, npm and Read the Docs mirrors, and the Zenodo dataset project URL points at the latest version, 10.5281/zenodo.25126033. Dataset unchanged at 410 companies and 9,919 rows (393 Form 10-K filers, 17 Form 20-F filers). No parser behaviour change.

**0.2.10:** dataset refresh to 421 companies and 10,106 rows (395 Form 10-K filers, 23 Form 20-F filers, 3 Form 40-F filers; 5,053 geographic revenue rows, 2,865 segment rows, 2,188 long-lived asset rows), with the bundled datahub CSVs regenerated from the live dataset. No parser behaviour change. MIT. Source: SEC EDGAR.

**0.2.11:** dataset refresh to 421 companies and 10,148 rows (395 Form 10-K filers, 23 Form 20-F filers, 3 Form 40-F filers; 5,082 geographic revenue rows, 2,881 segment rows, 2,185 long-lived asset rows), with the bundled datahub CSVs regenerated from the live dataset. Zenodo dataset citations now use the concept DOI 10.5281/zenodo.24744818. No parser behaviour change. MIT. Source: SEC EDGAR.

**0.2.12:** corrected year-on-year percentage point values (`yoy_pp`) in the bundled datahub CSVs, regenerated from the live dataset last updated 2026-12-23. Counts unchanged at 421 companies and 10,148 rows (395 Form 10-K filers, 23 Form 20-F filers, 3 Form 40-F filers; 5,082 geographic revenue rows, 2,881 segment rows, 2,185 long-lived asset rows). No parser behaviour change. MIT. Source: SEC EDGAR.

**0.2.19:** Data correction and provenance columns: 353 native-currency segment lines repaired to USD amounts using period-end foreign exchange rates, with the filing currency retained on each line. Counts unchanged at 583 tickers (581 distinct CIKs) and 29,473 rows (20,062 geographic revenue, 6,312 segment, 3,099 long-lived assets; 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers at latest published year), fiscal years 2016 to 2026, median depth 10 years per ticker. The lines CSV adds amount_currency, filing_currency, source, licence and dataset_updated_at columns, and the directory CSV adds dataset_updated_at, total_revenue_currency, filing_currency, source and licence columns. Amounts are USD, with amount_currency USD on every line. Labels are as filed. Last updated 2026-12-29. MIT. Source: SEC EDGAR.

**0.2.18:** Segment parse and backfill, third pass: segment lines rise from 6,261 to 6,312 and total rows rise from 29,422 to 29,473 (20,062 geographic revenue rows, 6,312 segment rows, 3,099 long-lived asset rows). New segment lines for AZN, BMY, PRU, SBAC and SKYD. SBAC latest total revenue corrected to the filed consolidated total, and the QCOM China label corrected to China (including Hong Kong) as filed for FY2022 to FY2025. Roster unchanged at 583 tickers (581 distinct CIKs; 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers at latest published year), fiscal years 2016 to 2026, median depth 10 years per ticker, 363 tickers at 10 years and 1 ticker at 11 years, 4,900 company-years. Labels are as filed and residual buckets are kept as filed. Last updated 2026-12-28. MIT. Source: SEC EDGAR.

**0.2.17:** Segment parse and backfill, second pass: segment lines rise from 6,092 to 6,261 and total rows rise from 29,253 to 29,422 (20,062 geographic revenue rows, 6,261 segment rows, 3,099 long-lived asset rows). Roster unchanged at 583 tickers (581 distinct CIKs; 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers at latest published year), fiscal years 2016 to 2026, median depth 10 years per ticker, 363 tickers at 10 years and 1 ticker at 11 years, 4,900 company-years. Labels are as filed and residual buckets are kept as filed. Last updated 2026-12-28. MIT. Source: SEC EDGAR.

**0.2.16:** dataset refresh, segment parse and backfill from 27,166 to 29,253 lines (20,062 geographic revenue rows, 6,092 segment rows, 3,099 long-lived asset rows), segment lines 4,005 to 6,092, roster, geographic revenue and long-lived assets unchanged, labels as filed: 583 tickers (581 distinct CIKs), 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers, fiscal years 2016 to 2026, median depth 10 years per ticker, 363 tickers at 10 years and 1 ticker at 11 years, 4,900 company-years, last updated 2026-12-28. MIT. Source: SEC EDGAR.

**0.2.15:** dataset refresh, history depth finish from 23,835 to 27,166 lines (20,062 geographic revenue rows, 4,005 segment rows, 3,099 long-lived asset rows), median depth 9 to 10 years per ticker, 363 tickers at 10 years and 1 ticker at 11 years, 4,900 company-years, fiscal years 2016 to 2026. Greater China ISO code corrections applied, labels as filed, no roster change: 583 tickers (581 distinct CIKs), 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers, last updated 2026-12-27. No parser behaviour change. MIT. Source: SEC EDGAR.

**0.2.14:** dataset refresh, coverage expands from 427 tickers (425 distinct CIKs) and 10,287 rows to 583 tickers (581 distinct CIKs) and 23,835 rows (546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers; 16,738 geographic revenue rows, 4,002 segment rows, 3,095 long-lived asset rows), last updated 2026-12-26. History is backfilled to FY2016: fiscal years 2016 to 2026, median depth 9 years per ticker, 274 tickers at 10 years, 4,041 company-years. Labels are as filed and residual buckets are kept as filed. Held and not covered: FTS, RGLD, GSAT, DKS, DRS, AWI, AXSM, BAM, CQP, BMRN, TEVA, SSNC, TGTX, RYTM, MGA, MOD, FLS and SITM pending review, ACGL and RGA (premium geography, not total revenue), and ODFL excluded (geographic bounds without exact amounts). China exposure ranking rises from 80 to 106 tickers, Taiwan semiconductor from 19 to 27, Australia from 15 to 19. No parser behaviour change. MIT. Source: SEC EDGAR.

**0.2.13:** dataset refresh to 427 tickers (425 distinct CIKs) and 10,287 rows (396 Form 10-K filers, 27 Form 20-F filers, 4 Form 40-F filers; 5,172 geographic revenue rows, 2,912 segment rows, 2,203 long-lived asset rows), last updated 2026-12-26, with the bundled datahub CSVs regenerated from the live dataset. Added HSBC (CIK 0001089113), VALE (CIK 0000917851), BP (CIK 0000313807), VMC (CIK 0001396009), PBR (CIK 0001119639) and TRI (CIK 0001075124). ACGL and RGA remain held because their geographic disclosure covers premiums, not total revenue. ODFL remains excluded because its filing gives geographic bounds without exact amounts. Labels are as filed, residual buckets are kept as filed, BP United Kingdom is a memo subset of Non-US, and TRI subtotals are not double counted with leaf lines. China exposure ranking rises from 78 to 80 tickers with VALE and PBR added; Taiwan semiconductor (19) and Australia (15) are unchanged. No parser behaviour change. MIT. Source: SEC EDGAR.

## What it will not do

- **Split a region into country estimates.** If a filer reports "Europe: 30%", it stays a
  region row. Apportioning it by GDP or fixed weights would fabricate figures the filer
  never disclosed.
- **Guess the "Total" row.** The total comes from the filing's own revenue figure.
- **Rescale a partial extract to look complete.** The consolidated total comes from the
  filing; place rows must cover ≥95% of it. Partitions that sum to 109% (overlapping
  subtotals) are also refused:

```
_build_result: rejecting: segment pct sum 109.2% (max single 29.3%)
```

- **Stop the R-file scan on the first miss.** An early version broke out of the loop on the
  first failed fetch, which cut the search short before reaching the geographic note in
  longer filings.

Combined place labels resolve on the **set** of places, not the label text. "Europe, the
Middle East and Africa" resolves to `{EUROPE, MEA}` and is EMEA. "U.S. and Canada" resolves
to `{US, CA}` and is North America.

Every wrong-table bug found in production (deposits mistaken for revenue, pension assets, an
equity-method JV, PP&E) was off by 3x or more, never subtly wrong, so the magnitude is
sanity-checked against something independent.

## Install

**PyPI**

```bash
pip install edgar-geo-revenue
```

**From source**

```bash
git clone https://github.com/Metricshour/edgar-geo-revenue.git
cd edgar-geo-revenue && pip install -e .
```

**Docker**

```bash
docker pull metricshur/edgar-geo-revenue
docker run --rm -it metricshur/edgar-geo-revenue
```

Image: [container image for the Python geo-revenue parser](https://hub.docker.com/r/metricshur/edgar-geo-revenue/)

## Listed on

Curated lists (add a row **only after** the listing PR merges):

- [awesome-quant market data list entry](https://github.com/wilsonfreitas/awesome-quant): Market Data & Data Sources

## SEC rate limits

The SEC requires a `User-Agent` with a real contact address and rate-limits to roughly 10
requests per second. Call `set_user_agent()` before use; requests without a genuine contact
get blocked. The library sleeps between filing fetches.

## Contribute

Wrong geographic numbers are worse than missing ones. High-value reports:

- **False positives**: wrong table (assets / deposits / pensions as revenue)
- **Missed notes**: filer discloses geo revenue, tool returns `None`
- **Label gaps**: place strings that should resolve and do not
- **Bad rejects / accepts**: partition logic too strict or too loose

Open a [parser bug report on GitHub](https://github.com/Metricshour/edgar-geo-revenue/issues) with ticker +
expected vs actual, or a [parser pull request on GitHub](https://github.com/Metricshour/edgar-geo-revenue/pulls)
with a regression case. Docs site: [parser documentation site linked from PyPI](https://metricshour.github.io/edgar-geo-revenue/).

## Where this comes from

This parser is the extraction layer behind the [parsed 10-K and 20-F geographic revenue tables](https://metricshour.com/research/datasets/geo-revenue/) on MetricsHour, where the dataset is available as CSV downloads rather than running the parser yourself.

Also available on: [Kaggle copy of the 583-ticker geo rows](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows) · [Hugging Face copy of the geographic revenue dataset](https://huggingface.co/datasets/Metricshour/sec-edgar-geographic-revenue-breakdowns) · [TypeScript edition of the geo-revenue parser](https://www.npmjs.com/package/edgar-geo-revenue) · [archived 421-company dataset on Zenodo (concept DOI)](https://doi.org/10.5281/zenodo.24744818) · [archived software record for this parser](https://doi.org/10.5281/zenodo.22279716) · [Docker edition of the geo-revenue parser](https://hub.docker.com/r/metricshur/edgar-geo-revenue/)

## Licence

MIT. Source: SEC EDGAR. See the [MIT licence text in the source repository](https://github.com/Metricshour/edgar-geo-revenue/blob/main/LICENSE).
