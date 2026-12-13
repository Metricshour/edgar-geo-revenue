# edgar-geo-revenue

Extract **geographic revenue breakdowns** from SEC EDGAR 10-K and 20-F filings. Give it a ticker, get back the revenue-by-country split the company actually disclosed.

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

The free dataset behind the screener is published as [company geographic revenue breakdowns from SEC filings](https://metricshour.com/research/datasets/geo-revenue/), covering 410 companies and 9,919 rows. Note: GM and GLW are partial in the current dataset, with FY2025 rows only (GM: United States / Non-U.S.; GLW: region rows), so their history is incomplete. Also on [Kaggle mirror of the geo-revenue dataset](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows) and [Zenodo record for the geo-revenue dataset](https://doi.org/10.5281/zenodo.24744818) (concept DOI 10.5281/zenodo.24744818, latest version DOI [10.5281/zenodo.25126033](https://doi.org/10.5281/zenodo.25126033)). MIT licensed. Source: SEC EDGAR.

## Install

```bash
pip install edgar-geo-revenue
```

A [TypeScript port on npm](https://www.npmjs.com/package/edgar-geo-revenue) of the same parser is also published.

## Links

- [MetricsHour home for macro and trade data](https://metricshour.com/): the site this parser powers
- [Screen stocks by revenue country](https://metricshour.com/screener/): screen 410 stocks by where they earn revenue
- [MetricsHour geo-revenue dataset downloads](https://metricshour.com/research/datasets/geo-revenue/): the free FY2023-FY2026 dataset
- [edgar-geo-revenue source repository](https://github.com/Metricshour/edgar-geo-revenue): source, issues and pull requests
- [Python package on PyPI](https://pypi.org/project/edgar-geo-revenue/)
- [edgar-geo-revenue Docker image](https://hub.docker.com/r/metricshur/edgar-geo-revenue)
- [SEC EDGAR geo rows on Kaggle](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows): 410 companies, 9,919 rows
- [Zenodo concept record for the dataset](https://doi.org/10.5281/zenodo.24744818): concept DOI 10.5281/zenodo.24744818

## Licence

MIT.
