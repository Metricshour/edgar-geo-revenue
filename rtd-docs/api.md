# API reference

## Setup

| Name | Meaning |
|---|---|
| `set_user_agent(agent)` | Set the SEC User-Agent (required before use) |
| `UserAgentNotSet` | Exception raised when no User-Agent is set |
| `__version__` | Package version (`"0.2.11"`) |

## Top level

| Name | Meaning |
|---|---|
| `fetch_geo_revenue(ticker, cik=None)` | Latest 10-K or 20-F geographic breakdown, or `None` |
| `resolve_cik(ticker, cik_map)` / `fetch_cik_map()` | Ticker to 10-digit CIK |
| `latest_10k_accession(cik)` | Latest 10-K or 20-F accession plus fiscal year |

Pass a 10-digit zero-padded CIK to `fetch_geo_revenue` to skip ticker resolution.

## Pipeline stages

| Name | Meaning |
|---|---|
| `find_geo_r_file(cik, accn)` / `find_geo_table(html)` / `parse_geo_table(table, html, fy=None)` | Lower-level pipeline stages |
| `build_result(pairs, total_rev, fiscal_year)` | Pair list to result, with partition guards |
| `resolve_segment_label(label)` | Label to ISO2 / region key / `None` |

## Vocabularies

| Name | Meaning |
|---|---|
| `SEG_MAP`, `REGION_SPLITS` | Label vocabulary and region registry |

## Return shape

```python
{
    "fiscal_year": 2026,
    "total_revenue_usd": 478834000000,
    "segments": [("US", 35.03), ("CN", 17.2)],       # country-level rows
    "region_segments": [("INTL", 47.76)],             # region-level rows
    "pct_coverage": 100.0,
}
```

`fetch_geo_revenue` returns `None` when no geographic disclosure is found. That is a normal outcome, not an error.

## Source

The full source, issue tracker and pull requests are in the [parser source and issue tracker on GitHub](https://github.com/Metricshour/edgar-geo-revenue). The parser is the extraction layer behind the [MetricsHour site behind the parser](https://metricshour.com/) and its [MetricsHour revenue-country screener](https://metricshour.com/screener/).
