"""Offline unit tests for XBRL member resolution."""

from __future__ import annotations

import unittest

from edgar_geo_revenue._xbrl import resolve_xbrl_member


class MemberResolveTests(unittest.TestCase):
    def test_country_code(self):
        self.assertEqual(resolve_xbrl_member("country:US"), "US")
        self.assertEqual(resolve_xbrl_member("country:cn"), "CN")

    def test_known_members(self):
        self.assertEqual(resolve_xbrl_member("us-gaap:DomesticMember"), "US")
        self.assertEqual(resolve_xbrl_member("us-gaap:ForeignMember"), "INTL")
        self.assertEqual(resolve_xbrl_member("us-gaap:EMEAMember"), "EMEA")
        self.assertEqual(resolve_xbrl_member("txn:RestOfAsiaMember"), "APAC")

    def test_rejects_product_member(self):
        self.assertIsNone(resolve_xbrl_member("us-gaap:AnalogMember"))


if __name__ == "__main__":
    unittest.main()
