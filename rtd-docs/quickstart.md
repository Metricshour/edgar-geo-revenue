# Quickstart

## Install

```bash
pip install edgar-geo-revenue
```

Python 3.10 or later. Two dependencies, installed automatically: `requests` and `beautifulsoup4`.

From source:

```bash
git clone https://github.com/Metricshour/edgar-geo-revenue.git
cd edgar-geo-revenue && pip install -e .
```

Docker:

```bash
docker pull metricshur/edgar-geo-revenue
docker run --rm -it metricshur/edgar-geo-revenue
```

## Set a User-Agent first

The SEC requires a `User-Agent` with a real contact address, and rate-limits to roughly 10 requests per second. There is **no default User-Agent**: calling without one raises `UserAgentNotSet`, rather than returning an empty result that would be indistinguishable from a company genuinely disclosing no geographic breakdown.

```python
import edgar_geo_revenue as egr

egr.set_user_agent("Your Name your@email.com")
```

You can also set it with the `EDGAR_GEO_USER_AGENT` environment variable.

## Fetch one ticker

```python
import edgar_geo_revenue as egr

egr.set_user_agent("Your Name your@email.com")

result = egr.fetch_geo_revenue("AAPL")
if result is None:
    print("AAPL: no geographic disclosure found (this is a normal outcome)")
else:
    print(f"AAPL: FY{result['fiscal_year']} revenue "
          f"${result['total_revenue_usd']:,} coverage {result['pct_coverage']}%")
    for code, pct in result["segments"]:
        print(f"    country {code}: {pct}%")
    for code, pct in result["region_segments"]:
        print(f"    region  {code}: {pct}%")
```

## Fetch several tickers

```python
import edgar_geo_revenue as egr

egr.set_user_agent("Your Name your@email.com")

for ticker in ["AAPL", "ASML", "MSFT"]:
    result = egr.fetch_geo_revenue(ticker)
    if result is None:
        print(f"{ticker}: no geographic disclosure found (this is a normal outcome)")
        continue
    print(f"{ticker}: FY{result['fiscal_year']} revenue "
          f"${result['total_revenue_usd']:,} coverage {result['pct_coverage']}%")
```

Requests are throttled to about 9 per second across the whole library, covering every request including the R-file scan.

## What the result means

| Field | Meaning |
|---|---|
| `fiscal_year` | Fiscal year the figures belong to, from the filing's own period metadata |
| `total_revenue_usd` | Total revenue for that year, in USD |
| `segments` | `[[ISO2, percent], …]`: resolved **country**-level rows |
| `region_segments` | `[[REGION, percent], …]`: rows that are genuinely region-level |
| `pct_coverage` | How much of total revenue the returned rows account for |

`None` means no geographic disclosure was found. That is a normal outcome: plenty of filers genuinely do not disclose one.

## See the data without running the parser

If you want the parsed dataset with screening across hundreds of stocks, that is live at the [MetricsHour screener](https://metricshour.com/screener/), built on this exact parser. The free dataset (389 companies, 9,521 rows, from SEC EDGAR 10-K and 20-F filings) is published at [MetricsHour's geographic revenue dataset page](https://metricshour.com/research/datasets/geo-revenue/), on [Kaggle](https://www.kaggle.com/datasets/metricshour/sec-edgar-geographic-revenue-v2) and on [Zenodo](https://doi.org/10.5281/zenodo.24744818).
