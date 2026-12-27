# SEC EDGAR Geographic Revenue Breakdowns (FY2016-FY2026)

Geographic revenue breakdowns for **583 tickers (581 distinct CIKs)**, FY2016 to FY2026,
parsed directly from SEC EDGAR 10-K, 20-F and 40-F filings (XBRL). **27,166 data rows**
(20,062 geographic revenue, 4,005 segment, 3,099 long-lived assets; 546 Form 10-K
filers, 31 Form 20-F filers, 6 Form 40-F filers),
each with the company, fiscal year, country or region, reported revenue and
share of total revenue.

Built by the [MetricsHour SEC filing data team](https://metricshour.com/) with the open-source
[edgar-geo-revenue](https://github.com/Metricshour/edgar-geo-revenue) parser
(0.2.15). Last updated 2026-12-27.

## Files

- `data/geo_revenue_lines_filtered.csv`: one row per company, fiscal year and
  country or region (27,166 data rows: revenue, segment, and long-lived assets
  where disclosed).
- `data/geo_revenue_directory.csv`: one row per company: ticker, company name
  and latest published fiscal year (583 tickers (581 distinct CIKs)).
- `filter_meta.json`: publish-floor filter metadata.
- `LICENSE`: MIT.

## Links

- Dataset page: [company sales by country, MetricsHour dataset page](https://metricshour.com/research/datasets/geo-revenue/)
- Kaggle: https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows
- Hugging Face: https://huggingface.co/datasets/Metricshour/sec-edgar-geographic-revenue-breakdowns
- Zenodo concept DOI: https://doi.org/10.5281/zenodo.24744818

## License

MIT. Source: SEC EDGAR.
