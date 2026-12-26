# Design notes

These are the expensive lessons from running this parser in production on the [MetricsHour live markets platform](https://metricshour.com/). Each one is a heuristic that looks reasonable, was tried, produced wrong numbers, and was removed.

## Why this is harder than it looks

Fetching the filing is the easy part. The problem is that "revenue by geography" has no standard location, table shape, or label vocabulary anywhere in EDGAR:

- **The XBRL geographic tags are incomplete.** Plenty of filers disclose a geographic split in the rendered financial-statement pages while tagging little or nothing usable, so an XBRL-only approach silently reports "no data" for companies that clearly disclosed one.
- **The table is in an unpredictable R-file.** The rendered filing is split into `R1.htm`, `R2.htm` through `R200.htm`, and the geographic note can be anywhere in that range.
- **Label vocabulary is unbounded.** "United States", "U.S.", "US and Canada", "Europe, the Middle East and Africa (EMEA)", "Non-US", "Greater China", "Rest of world", with or without footnote markers, Oxford commas, ampersands, and parenthetical abbreviations.
- **Neighbouring tables look almost identical.** Long-lived assets by geography, deposits by geography, and pension assets by geography all sit near the revenue note and share its row labels.

This library encodes the selection and resolution rules that survived a production audit of **463 SEC filers**. Of those, **262 had a usable geographic disclosure**; a large share of the remainder genuinely do not disclose one, which is a legitimate result rather than a parser failure. That audit is what powers the coverage on the [MetricsHour production screener](https://metricshour.com/screener/), the same rules, the same rejections, applied to every stock in the dataset.

## What deliberately does not happen

**A region-level disclosure is never split into per-country estimates.** If a filer reports "Europe: 30%", it is tempting to apportion that across European countries by GDP or by some fixed weighting. `REGION_SPLITS` exists in this codebase as a registry of which labels are regions, and its weights are never used to manufacture country rows. Doing so fabricates data that the filer never disclosed. Region rows are returned as region rows, which is why the revenue-country screener shows region-level exposure for some stocks instead of inventing a country split.

**Combined place labels are keyed on the resolved set, not the label text.** "Europe, the Middle East and Africa" resolves to `{EUROPE, MEA}` and is EMEA. "U.S. and Canada" resolves to `{US, CA}` and is North America. Keying on the resolved set covers every punctuation variant at once, which an exact-string match cannot, and before this existed, those disclosures were dropped rather than stored.

**There is no safe heuristic for picking the "Total" row.** Attempts to identify it positionally or by label produced wrong denominators. The total comes from the filing's own revenue figure instead.

**The R-file scan must not stop at the first miss.** An early implementation broke out of the loop on the first failed fetch, which truncated the search well before reaching the geographic note in longer filings.

**A partition that does not add up is rejected, not rescaled.** If resolved country percentages sum to 109%, the rows are overlapping subtotals rather than a partition, and returning them scaled to 100% would invent a split. The library refuses and logs why:

```
_build_result: rejecting: segment pct sum 109.2% (max single 29.3%)
```

**Sanity-check the magnitude against something independent.** Every wrong-table bug found in production (deposits mistaken for revenue, pension assets, an equity-method JV, PP&E) was off by 3x or more, never subtly wrong. Wide bounds catch all of them without false-positiving on ordinary growth.

## Contributing

Wrong geographic numbers are worse than missing ones. High-value reports:

- **False positives**: wrong table (assets / deposits / pensions as revenue)
- **Missed notes**: filer discloses geo revenue, tool returns `None`
- **Label gaps**: place strings that should resolve and do not
- **Bad rejects / accepts**: partition logic too strict or too loose

Open a [GitHub issue](https://github.com/Metricshour/edgar-geo-revenue/issues) with ticker plus expected vs actual, or a [pull request on GitHub](https://github.com/Metricshour/edgar-geo-revenue/pulls) with a regression case.

## The dataset behind the parser

The parser powers the free [dataset of company revenue by country](https://metricshour.com/research/datasets/geo-revenue/) (583 tickers (581 distinct CIKs), FY2016-FY2026, 23,835 rows, last updated 26 December 2026), published on [Zenodo dataset archive](https://doi.org/10.5281/zenodo.24744818), Figshare, [Kaggle dataset mirror](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows), Hugging Face, Mendeley Data and Harvard Dataverse.
