"""Fetch outcome codes and thread-local last-result helpers."""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass
from typing import Optional

# Stable reason codes
OK = "ok"
NO_CIK = "no_cik"
NO_FILING = "no_filing"
NO_GEO_REPORT = "no_geo_report"
ASSET_ONLY = "asset_only"
SEGMENT_ONLY = "segment_only"
LABELS_UNRESOLVED = "labels_unresolved"
COVERAGE_LOW = "coverage_low"
SUM_OVER = "sum_over"
UNIT_FAIL = "unit_fail"
TIMEOUT = "timeout"
PARSE_EMPTY = "parse_empty"

REASON_CODES = frozenset(
    {
        OK,
        NO_CIK,
        NO_FILING,
        NO_GEO_REPORT,
        ASSET_ONLY,
        SEGMENT_ONLY,
        LABELS_UNRESOLVED,
        COVERAGE_LOW,
        SUM_OVER,
        UNIT_FAIL,
        TIMEOUT,
        PARSE_EMPTY,
    }
)


@dataclass
class FetchOutcome:
    """Result of one ticker fetch attempt, success or typed failure."""

    ticker: str
    reason: str
    data: Optional[dict] = None
    source: Optional[str] = None  # xbrl_geo | xbrl_segment | html_summary | html_blind
    cik: Optional[str] = None
    accession: Optional[str] = None
    detail: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.reason == OK and self.data is not None


_thread_local = threading.local()


def set_last_outcome(outcome: FetchOutcome) -> None:
    """Store *outcome* for the current thread."""
    _thread_local.outcome = outcome


def get_last_outcome() -> Optional[FetchOutcome]:
    """Return the last outcome set on this thread, or None."""
    return getattr(_thread_local, "outcome", None)


def append_outcome_jsonl(path: str, outcome: FetchOutcome) -> None:
    """Append one JSON object line for *outcome* to *path*."""
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(outcome), ensure_ascii=False) + "\n")
