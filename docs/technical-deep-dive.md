---
title: "Deep-Dive: The Engineering Behind SEC EDGAR Geographic Revenue Extraction"
description: "A comprehensive look at why extracting geographic revenue breakdowns from SEC EDGAR 10-K and 20-F filings is a deceptively hard data engineering problem."
image: "https://cdn.metricshour.com/social/pipeline_flowchart.png"
layout: default
---

# Deep-Dive: The Engineering Behind SEC EDGAR Geographic Revenue Extraction

Extracting geographic revenue breakdowns from US SEC EDGAR filings sounds like a solved problem. After all, the SEC mandated XBRL (eXtensible Business Reporting Language) years ago to turn unstructured disclosures into structured, machine-readable data.

However, if you attempt to build a global fundamentals database using *only* XBRL, you will find a massive black hole where geographic segment data should be. 

This deep-dive explains why geographic extraction is one of the most deceptively hard engineering challenges in financial NLP, and explores the architecture behind the open-source library [**`edgar-geo-revenue`**](https://github.com/Metricshour/edgar-geo-revenue).

---

## 1. Why Naive Parsers and XBRL Fail

A production audit of **463 SEC filers** revealed that while **262 filers** had clean, usable geographic revenue tables in their human-readable HTML disclosures, a staggering portion of these disclosures were completely tagged with generic, empty, or custom extension XBRL tags that made them invisible to XBRL-only scrapers. 

A naive approach fails because of four core systemic problems in the SEC EDGAR ecosystem:

### Problem A: Incomplete & Custom XBRL Tagging
Companies often use custom XBRL extensions or fail to apply standard tags to geographic footnotes. If a company discloses a visual table detailing "Revenue from Europe, Middle East and Africa (EMEA)" but tags it with a custom extension, standard XBRL-based tools will return `None`.

### Problem B: Unpredictable HTML Document Routing
The SEC splits a rendered filing into several individual files, named `R1.htm`, `R2.htm`, up to `R200.htm`. Naive approaches might stop scanning after the main financial statements, missing the geographic notes section entirely which typically sits deep inside the document array (e.g. `R48.htm` or `R112.htm`).

### Problem C: Unbound Label Vocabulary
Unlike financial statement line items (like `Revenues`), geographic labels have zero vocabulary constraints. Companies are free to report geography using any string they prefer:
- `"United States"`
- `"U.S."`
- `"US and Canada"`
- `"Europe, Middle East and Africa (EMEA)"`
- `"Greater China"`
- `"Rest of world"`

### Problem D: The Neighboring Table Trap
Long-lived assets, pension assets, PP&E, or deposits by geography are often disclosed right next to geographic revenue. They use identical geographic row labels and sit in adjacent tables, triggering countless false-positive matches for simple regex-based table extractors.

---

## 2. The Extraction & Validation Pipeline

To handle these challenges, `edgar-geo-revenue` implements a robust, sequential, zero-dependency pipeline optimized for fair access and mathematical precision:

![SEC EDGAR Geographic Notes Parsing Pipeline](https://cdn.metricshour.com/social/pipeline_flowchart.png)

### The Pipeline Steps:
1. **CIK Resolution:** Translates ticker symbols to standard, 10-digit, zero-padded Central Index Keys (CIK) using the SEC's canonical ticker mapping.
2. **Accession Retrieval:** Queries the SEC Submissions API to find the accession number of the latest 10-K / 20-F filing.
3. **XBRL instance (primary, 0.2.0+):** Parse dimensional revenue facts on geographic axes; fall back to place-like business-segment members with a distinct source tag.
4. **FilingSummary targeting:** Prefer R-files named in `FilingSummary.xml` as geographic / revenue-disaggregation reports (one request replaces a long blind walk).
5. **HTML Scan Loop (fallback):** Sequentially scans the filing's sub-document range when summary targeting finds nothing. It refuses to break early on a single missed page.
6. **Keyword & Content Filter:** Discovers geographic tables by identifying high-frequency geographic clusters (e.g. pairs like `"Americas" & "Greater China"` or `"Domestic" & "International"`) and screens out false positives (e.g. table headers mentioning "long-lived assets" or "pension plan contributions").
7. **Partition Assertion:** Validates that the parsed rows sum near 100% of total revenue. Overlapping regions and multi-level subtotals are rejected rather than force-scaled. Failures are recorded as typed outcome codes for coverage audits.

---

## 3. Set-Based Label Resolution

One of the library's most powerful architectural features is its approach to label normalization. Exact-string matching is fragile and fails when faced with footnotes, punctuation variances, or shorthand.

Instead of matching strings, `edgar-geo-revenue` implements a **Set-Based Label Resolver**. It tokenizes and normalizes incoming strings into lowercase token sets, then maps those token sets to unified targets.

![Set-Based Geographic Label Resolver](https://cdn.metricshour.com/social/label_resolver.png)

This set-based mapping has several major benefits:
- **Punctuation Immunity:** `"U.S. and Canada"`, `"US & Canada"`, and `"US, Canada"` all resolve to the same underlying token set: `{'us', 'canada'}`.
- **Unified Region Keying:** Combined places (like `{US, CA}`) map cleanly to their unified regional target (`North America`) without needing a giant combinatoric string list.
- **No GDP Fabrications:** If a company reports only at the regional level (e.g., `"EMEA: 30%"`), the resolver preserves the region and yields region segments. It *never* splits regions into per-country estimates using arbitrary country GDP weights, as doing so manufactures fake, un-disclosed data.

---

## 4. Production Audit & Validation Rejections

The rules in `edgar-geo-revenue` are built on real-world edge cases discovered in an audit of 463 SEC filers. A primary takeaway from this audit was that **wrong numbers are infinitely worse than missing numbers**. 

![Production Audit Results Dashboard](https://cdn.metricshour.com/social/audit_dashboard.png)

### Strict Sum Rejections
A common parser bug is accepting geographic tables that are actually nested subtotals. For example, a company might disclose:
- United States: 40%
- Europe: 30%
- United Kingdom: 10% (nested inside Europe)
- Asia Pacific: 30%

The sum of these rows is 110%. A naive parser might force-scale these figures down to 100% (or assume "United Kingdom" is a separate top-level partition), creating false representations of the company's regional exposure. 

`edgar-geo-revenue` rejects any partition that does not sum to 100% (within a small margin) and logs a warning:
```bash
WARNING:edgar_geo_revenue._parser:_build_result: rejecting - segment sum 109.2% (max single 29.3%)
```

---

## 5. Summary and Getting Started

By pairing heuristic HTML scanning with strict mathematical partition checks and set-based label mapping, `edgar-geo-revenue` achieves production-grade accuracy with only two dependencies (`requests` and `beautifulsoup4`).

### Quickstart:

```python
import edgar_geo_revenue as egr

# The SEC blocks requests carrying generic or missing contact headers.
egr.set_user_agent("Your Name your@email.com")

# Fetch and print the geographic revenue split
result = egr.fetch_geo_revenue("AAPL")
print(result)
```

### Output:
```json
{
  "fiscal_year": 2026,
  "total_revenue_usd": 478834000000,
  "segments": [
    ["US", 35.03],
    ["CN", 17.2]
  ],
  "region_segments": [
    ["INTL", 47.76]
  ],
  "pct_coverage": 100.0
}
```

The library is fully open source under the MIT license. Explore the code, contribute bug fixes or label mappings, or test it on your own tickers today!

- **GitHub Repository:** [edgar-geo-revenue repository on GitHub](https://github.com/Metricshour/edgar-geo-revenue)
- **Documentation:** [GitHub Pages parser documentation](https://metricshour.github.io/edgar-geo-revenue/)
- **PyPI Package:** [install edgar-geo-revenue from PyPI](https://pypi.org/project/edgar-geo-revenue/)
- **Dataset (421 companies, 10,106 rows):** [revenue-by-country dataset behind this parser](https://metricshour.com/research/datasets/geo-revenue/) · [Kaggle copy of the geo-revenue rows](https://www.kaggle.com/datasets/metricshour/sec-edgar-10k-20f-geo-rows) · [Zenodo archive of the dataset](https://doi.org/10.5281/zenodo.24744818) (latest version: [10.5281/zenodo.25343628](https://doi.org/10.5281/zenodo.25343628))
