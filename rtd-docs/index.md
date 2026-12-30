# edgar-geo-revenue

Library documentation: install the package, call it with a ticker, and get back the revenue-by-country split the company actually disclosed in its SEC EDGAR 10-K, 20-F or 40-F filing.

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

No database, no API key, no account. Two dependencies: `requests` and `beautifulsoup4`. Python 3.10 or later.

## Where this comes from

This is the extraction layer from [MetricsHour financial data platform](https://metricshour.com/), the financial-intelligence site that parses SEC 10-K and 20-F filings for geographic revenue, bilateral trade and macro data. If you want the parsed dataset with screening across hundreds of stocks rather than running the parser one ticker at a time, that is live at the [MetricsHour screener](https://metricshour.com/screener/). The screener is built on this exact parser, so the numbers you get here are the numbers behind it.

The free dataset behind the screener is published as [company geographic revenue breakdowns from SEC filings](https://metricshour.com/research/datasets/geo-revenue/), covering 583 tickers (581 distinct CIKs) and 29,473 rows (546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers), last updated 29 December 2026. Also on [Kaggle mirror of the geo-revenue dataset](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows) and [Zenodo record for the geo-revenue dataset](https://doi.org/10.5281/zenodo.24744818) (concept DOI 10.5281/zenodo.24744818). MIT licensed. Source: SEC EDGAR.

## Install

```bash
pip install edgar-geo-revenue
```

A [TypeScript port on npm](https://www.npmjs.com/package/edgar-geo-revenue) of the same parser is also published.

## Links

- [edgar-geo-revenue source repository](https://github.com/Metricshour/edgar-geo-revenue): source, issues and pull requests
- [Python package on PyPI](https://pypi.org/project/edgar-geo-revenue/)
- [edgar-geo-revenue Docker image](https://hub.docker.com/r/metricshur/edgar-geo-revenue)
- [SEC EDGAR geo rows on Kaggle](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows): 583 tickers (581 distinct CIKs), 29,473 rows
- [Zenodo concept record for the dataset](https://doi.org/10.5281/zenodo.24744818): concept DOI 10.5281/zenodo.24744818

## Licence

MIT. Source: SEC EDGAR.

Release 29 Dec 2026: Data correction and provenance columns: 353 native-currency segment lines repaired to USD amounts using period-end foreign exchange rates, with the filing currency retained on each line. Counts unchanged at 583 tickers (581 distinct CIKs) and 29,473 rows (20,062 geographic revenue, 6,312 segment, 3,099 long-lived assets; 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers at latest published year), fiscal years 2016 to 2026, median depth 10 years per ticker. The lines CSV adds amount_currency, filing_currency, source, licence and dataset_updated_at columns, and the directory CSV adds dataset_updated_at, total_revenue_currency, filing_currency, source and licence columns. Amounts are USD, with amount_currency USD on every line. Labels are as filed. Last updated 2026-12-29. MIT. Source: SEC EDGAR.
