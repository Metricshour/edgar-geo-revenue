# SEC EDGAR Geographic Revenue Breakdowns (FY2016-FY2026)

Geographic revenue breakdowns for **583 tickers (581 distinct CIKs)**, FY2016 to FY2026,
parsed directly from SEC EDGAR 10-K, 20-F and 40-F filings (XBRL). **29,473 data rows**
(20,062 geographic revenue, 6,312 segment, 3,099 long-lived assets; 546 Form 10-K
filers, 31 Form 20-F filers, 6 Form 40-F filers),
each with the company, fiscal year, country or region, reported revenue and
share of total revenue.

Built by the [MetricsHour SEC filing data team](https://metricshour.com/) with the open-source
[edgar-geo-revenue](https://github.com/Metricshour/edgar-geo-revenue) parser
(0.2.19). Last updated 2026-12-29.

## Files

- `data/geo_revenue_lines_filtered.csv`: one row per company, fiscal year and
  country or region (29,473 data rows: revenue, segment, and long-lived assets
  where disclosed). Columns include amount_currency, filing_currency, source,
  licence and dataset_updated_at.
- `data/geo_revenue_directory.csv`: one row per company: ticker, company name
  and latest published fiscal year (583 tickers (581 distinct CIKs)). Columns
  include dataset_updated_at, total_revenue_currency, filing_currency, source
  and licence.
- `filter_meta.json`: publish-floor filter metadata.
- `LICENSE`: MIT.

## Links

- Dataset page: [company sales by country, MetricsHour dataset page](https://metricshour.com/research/datasets/geo-revenue/)
- Kaggle: https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows
- Hugging Face: https://huggingface.co/datasets/Metricshour/sec-edgar-geographic-revenue-breakdowns
- Zenodo concept DOI: https://doi.org/10.5281/zenodo.24744818

## License

MIT. Source: SEC EDGAR.

Release 29 Dec 2026: Data correction and provenance columns: 353 native-currency segment lines repaired to USD amounts using period-end foreign exchange rates, with the filing currency retained on each line. Counts unchanged at 583 tickers (581 distinct CIKs) and 29,473 rows (20,062 geographic revenue, 6,312 segment, 3,099 long-lived assets; 546 Form 10-K filers, 31 Form 20-F filers, 6 Form 40-F filers at latest published year), fiscal years 2016 to 2026, median depth 10 years per ticker. The lines CSV adds amount_currency, filing_currency, source, licence and dataset_updated_at columns, and the directory CSV adds dataset_updated_at, total_revenue_currency, filing_currency, source and licence columns. Amounts are USD, with amount_currency USD on every line. Labels are as filed. Last updated 2026-12-29. MIT. Source: SEC EDGAR.
