#!/usr/bin/env python3
"""Live SEC regression for the audit cases (items 1–4).

Requires EDGAR_GEO_USER_AGENT (or egr.set_user_agent).

Hard-fail tickers: GM, TXN, ISRG, MCD
Soft-warn tickers: SLB, FLEX, APO, BX
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import edgar_geo_revenue as egr

HARD = ("GM", "TXN", "ISRG", "MCD")
SOFT = ("SLB", "FLEX", "APO", "BX")


def main() -> int:
    ua = os.environ.get("EDGAR_GEO_USER_AGENT") or os.environ.get("EDGAR_GEO_REVENUE_USER_AGENT")
    if not ua:
        print("Set EDGAR_GEO_USER_AGENT first", file=sys.stderr)
        return 2
    egr.set_user_agent(ua)

    hard_fail = 0
    for t in HARD + SOFT:
        o = egr.fetch_geo_revenue_with_outcome(t)
        d = o.data or {}
        places = (d.get("segments") or []) + (d.get("region_segments") or [])
        print(
            f"{t:5} reason={o.reason:16} source={str(o.source or d.get('source') or '-'):14} "
            f"cov={d.get('pct_coverage')} places={len(places)} detail={o.detail or ''}"
        )
        if t in HARD and not o.ok:
            hard_fail += 1
        if t in SOFT and not o.ok:
            print(f"  WARN soft ticker {t} did not parse ({o.reason})", file=sys.stderr)
    return 1 if hard_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
