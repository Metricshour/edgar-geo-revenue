# SEC EDGAR Geographic Revenue Breakdowns (FY2023-FY2026)

Geographic revenue breakdowns for **421 US-listed companies**, FY2023 to FY2026,
parsed directly from SEC EDGAR 10-K, 20-F and 40-F filings (XBRL). **10,148 data rows**
(5,082 geographic revenue, 2,881 segment, 2,185 long-lived assets; 395 Form 10-K
filers, 23 Form 20-F filers, 3 Form 40-F filers),
each with the company, fiscal year, country or region, reported revenue and
share of total revenue.

Built by [MetricsHour](https://metricshour.com/) with the open-source
[edgar-geo-revenue](https://github.com/Metricshour/edgar-geo-revenue) parser
(0.2.12). Last updated 2026-12-23, with corrected year-on-year
percentage point values; counts unchanged.

## Files

- `data/geo_revenue_lines_filtered.csv`: one row per company, fiscal year and
  country or region (10,148 data rows: revenue, segment, and long-lived assets
  where disclosed).
- `data/geo_revenue_directory.csv`: one row per company: ticker, company name
  and latest published fiscal year (421 companies).
- `filter_meta.json`: publish-floor filter metadata.
- `LICENSE`: MIT.

## Links

- Dataset page: https://metricshour.com/research/datasets/geo-revenue/
- Kaggle: https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows
- Hugging Face: https://huggingface.co/datasets/Metricshour/sec-edgar-geographic-revenue-breakdowns
- Zenodo concept DOI: https://doi.org/10.5281/zenodo.24744818

## License

MIT. Source: SEC EDGAR.
