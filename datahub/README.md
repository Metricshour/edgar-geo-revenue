# SEC EDGAR Geographic Revenue Breakdowns (FY2023-FY2026)

Geographic revenue breakdowns for **389 US-listed companies**, FY2023 to FY2026,
parsed directly from SEC EDGAR 10-K and 20-F filings (XBRL). **9,521 data rows**,
each with the company, fiscal year, country or region, reported revenue and
share of total revenue.

Built by [MetricsHour](https://metricshour.com/) with the open-source
[edgar-geo-revenue](https://github.com/Metricshour/edgar-geo-revenue) parser
(0.2.1).

## Files

- `data/geo_revenue_lines_filtered.csv`: one row per company, fiscal year and
  country or region (9,521 data rows: revenue, segment, and long-lived assets
  where disclosed).
- `data/geo_revenue_directory.csv`: one row per company: ticker, company name
  and latest published fiscal year (389 companies).
- `LICENSE`: MIT.

## Links

- Dataset page: https://metricshour.com/research/datasets/geo-revenue/
- Screener: https://metricshour.com/screener/
- Figshare DOI: https://doi.org/10.6084/m9.figshare.35233993
- Kaggle: https://www.kaggle.com/datasets/metricshour/sec-edgar-geographic-revenue-v2
- Zenodo concept DOI: https://doi.org/10.5281/zenodo.24744818
- Zenodo latest version DOI: https://doi.org/10.5281/zenodo.25124101
- Harvard Dataverse DOI: https://doi.org/10.7910/DVN/ZLC2MK
- Mendeley Data DOI: https://doi.org/10.17632/pdy9sj53xj.1

## License

MIT. Source data is public SEC EDGAR filings.
