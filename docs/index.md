---
title: edgar-geo-revenue
---

# edgar-geo-revenue

Extract **geographic revenue breakdowns** from SEC EDGAR 10-K filings — the revenue-by-country
split a company actually disclosed, resolved to ISO country codes.

```python
import edgar_geo_revenue as egr
egr.set_user_agent("Your Name your@email.com")
egr.fetch_geo_revenue("AAPL")
# {'fiscal_year': 2025, 'total_revenue_usd': 416161000000,
#  'segments': [['US', 36.47], ['CN', 15.47]],
#  'region_segments': [['INTL', 48.06]], 'pct_coverage': 100.0}
```

[Source on GitHub](https://github.com/metricshour-netizen/edgar-geo-revenue) ·
[MIT licensed](https://github.com/metricshour-netizen/edgar-geo-revenue/blob/main/LICENSE)

## Why geographic revenue is hard to extract

The filing is easy to fetch. The difficulty is that revenue-by-geography has no standard
location, table shape, or label vocabulary in EDGAR:

- **XBRL geographic tags are incomplete.** Many filers disclose a geographic split in the
  rendered statements while tagging little or nothing usable, so an XBRL-only approach reports
  "no data" for companies that plainly disclosed one.
- **The note lives in an unpredictable R-file**, anywhere from `R1.htm` to `R200.htm`.
- **Label vocabulary is unbounded** — "U.S.", "US and Canada", "Europe, the Middle East and
  Africa (EMEA)", "Non-US", "Greater China", "Rest of world", with arbitrary footnote markers
  and punctuation.
- **Adjacent tables are near-identical** — long-lived assets, deposits and pension assets by
  geography sit beside the revenue note and share its row labels.

Rules here survived a production audit of **463 SEC filers**, of which **262 had a usable
geographic disclosure**. Much of the remainder genuinely do not disclose one.

## What it deliberately refuses to do

Each of these is a plausible heuristic that was tried in production, produced wrong numbers,
and was removed:

- **Never splits a region-level disclosure into per-country estimates.** "Europe: 30%" stays a
  region row. Apportioning it by GDP or fixed weights fabricates figures the filer never
  reported.
- **Never guesses the "Total" row.** No positional or label-based heuristic proved safe; the
  denominator comes from the filing's own revenue figure.
- **Never rescales a partition that does not add up.** Country percentages summing to 109% are
  overlapping subtotals, not a partition — the result is rejected with a logged reason rather
  than normalised to 100%.
- **Never stops the R-file scan at the first failed fetch**, which truncates the search before
  reaching the note in longer filings.

Combined place labels are resolved on the **set** of places, not the label text, so
`{EUROPE, MEA}` is recognised as EMEA and `{US, CA}` as North America across every punctuation
variant.

## Returned fields

| Field | Meaning |
|---|---|
| `fiscal_year` | Fiscal year from the filing's own period metadata |
| `total_revenue_usd` | Total revenue for that year, USD |
| `segments` | `[[ISO2, percent], …]` country-level rows |
| `region_segments` | `[[REGION, percent], …]` genuinely region-level rows |
| `pct_coverage` | Share of total revenue the rows account for |

`None` means no geographic disclosure was found — a normal result, not an error.

---

Built from the extraction layer behind [MetricsHour](https://metricshour.com), which publishes
geographic revenue exposure for listed companies alongside macro and trade data. For the parsed
dataset with country pages and screening, see
[metricshour.com/screener](https://metricshour.com/screener).
