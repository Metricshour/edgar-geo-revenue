"""Fetch the geographic revenue breakdown for a few tickers."""
import logging

import edgar_geo_revenue as egr

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

# The SEC blocks requests without a genuine contact address.
egr.set_user_agent("your-project your@email.com")

for ticker in ("AAPL", "ASML", "MSFT"):
    result = egr.fetch_geo_revenue(ticker)
    if result is None:
        print(f"{ticker}: no geographic disclosure found (this is a normal outcome)")
        continue
    print(f"{ticker}: FY{result['fiscal_year']} "
          f"revenue ${result['total_revenue_usd']:,.0f} "
          f"coverage {result['pct_coverage']}%")
    for code, pct in result["segments"]:
        print(f"    country {code}: {pct}%")
    for code, pct in result["region_segments"]:
        print(f"    region  {code}: {pct}%")
