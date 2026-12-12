"""Offline unit tests for label/regex fixes (item 4)."""

from __future__ import annotations

import unittest

from edgar_geo_revenue._parser import (
    _REVENUE_ROW_LABEL_RE,
    _clean_geo_cell,
    _normalize_seg,
    _resolve_seg,
)


class RevenueRowRegexTests(unittest.TestCase):
    def test_gm_total_net_sales_and_revenue(self):
        n = _normalize_seg("Total net sales and revenue (Note 3)")
        self.assertTrue(_REVENUE_ROW_LABEL_RE.match(n))

    def test_rejects_bare_total(self):
        self.assertIsNone(_REVENUE_ROW_LABEL_RE.match(_normalize_seg("Total")))


class ResolveSegTests(unittest.TestCase):
    def test_foreign(self):
        self.assertEqual(_resolve_seg("Foreign"), "INTL")

    def test_residual_other(self):
        self.assertEqual(_resolve_seg("Other"), "ROW")
        self.assertEqual(_resolve_seg("All other"), "ROW")

    def test_nested_other_stays_none(self):
        self.assertIsNone(_resolve_seg("U.S. | Other"))

    def test_pipe_concentration_risk(self):
        self.assertEqual(
            _resolve_seg("United States | Geographic Concentration Risk"), "US"
        )

    def test_clean_geo_cell(self):
        self.assertEqual(
            _clean_geo_cell("China | Geographic Concentration Risk"),
            "China",
        )

    def test_territories_and_regions(self):
        self.assertEqual(_resolve_seg("Puerto Rico"), "PR")
        self.assertEqual(_resolve_seg("Western Europe"), "EUROPE")
        self.assertEqual(_resolve_seg("Oceania"), "APAC")
        self.assertEqual(_resolve_seg("Middle East"), "MEA")


if __name__ == "__main__":
    unittest.main()
