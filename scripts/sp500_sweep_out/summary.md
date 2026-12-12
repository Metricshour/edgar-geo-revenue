# S&P 500 missing sweep (199 tickers)

Source missing list: /tmp/sp500-sweep/missing.csv (199 symbols).
Parser: edgar-geo-revenue 0.2.0.

## Category counts

- **summary_asset**: 92
- **summary_geo_html**: 53
- **recovered_ok**: 39
- **no_geo_report**: 12
- **no_filing**: 3

## Reason counts

- `no_geo_report`: 104
- `parse_empty`: 51
- `ok`: 39
- `no_filing`: 3
- `sum_over`: 1
- `coverage_low`: 1

## Recovered (39)

- **C** (Financials): source=xbrl_geo cov=100.0 places=3 reports=
- **GLW** (Information Technology): source=html_summary cov=78.8 places=3 reports=Revenue - Schedule of Disaggregation of Revenue (Details) (R57.htm), Reportable Segments - Schedule of Information Conce
- **EMR** (Industrials): source=xbrl_geo cov=100.0 places=2 reports=BUSINESS SEGMENTS INFORMATION - Schedule of Financial Information by Geographic Area (Details) (R118.htm)
- **FLEX** (Information Technology): source=xbrl_geo cov=100.0 places=8 reports=REVENUE - Schedule of Disaggregation of Revenue (Details) (R72.htm), SEGMENT REPORTING - Schedule of Geographic Informat
- **GM** (Consumer Discretionary): source=html_summary cov=89.6 places=2 reports=Segment Reporting - Revenues and long-lived assets by geographic region (Details) (R116.htm)
- **ISRG** (Health Care): source=xbrl_geo cov=100.0 places=2 reports=Revenue - Revenue Disaggregated by Types and Geography (Details) (R56.htm)
- **MAR** (Consumer Discretionary): source=xbrl_segment cov=100.0 places=3 reports=
- **MCD** (Consumer Discretionary): source=xbrl_segment cov=100.0 places=2 reports=Segment and Geographic Information (R13.htm), Segment and Geographic Information (Tables) (R27.htm), Segment and Geograp
- **PM** (Consumer Staples): source=xbrl_segment cov=100.0 places=2 reports=
- **SLB** (Energy): source=xbrl_geo cov=100.0 places=6 reports=Segment Information - Revenue by Geographic Area (Detail) (R92.htm), Segment Information - Summary of North America and 
- **TXN** (Information Technology): source=xbrl_geo cov=100.0 places=6 reports=Description of Business, Including Segment and Geographic Area Information - Schedule of Revenue by Geographic Area (Det
- **AFL** (Financials): source=xbrl_segment cov=100.0 places=2 reports=
- **CBOE** (Financials): source=html_summary cov=100.0 places=2 reports=SEGMENT REPORTING - Geographical Information (Details) (R85.htm)
- **COR** (Health Care): source=xbrl_segment cov=100.0 places=2 reports=
- **CHD** (Consumer Staples): source=xbrl_segment cov=100.0 places=2 reports=
- **CL** (Consumer Staples): source=xbrl_geo cov=100.0 places=6 reports=
- **CPRT** (Industrials): source=xbrl_geo cov=100.0 places=2 reports=Segments and Other Geographic Reporting (R25.htm), Segments and Other Geographic Reporting (Tables) (R43.htm), Segments 
- **DPZ** (Consumer Discretionary): source=xbrl_segment cov=100.0 places=2 reports=
- **DASH** (Consumer Discretionary): source=xbrl_geo cov=100.0 places=2 reports=
- **EME** (Industrials): source=xbrl_geo cov=100.0 places=2 reports=Revenue from Contracts with Customers - Schedule of Disaggregation of Revenues (Details) (R54.htm)
- **ETR** (Utilities): source=html_summary cov=98.7 places=1 reports=Revenue (Disaggregation of Revenue) (Details) (R149.htm)
- **EOG** (Energy): source=xbrl_segment cov=100.0 places=1 reports=
- **GNRC** (Industrials): source=xbrl_segment cov=100.0 places=2 reports=
- **IBKR** (Financials): source=xbrl_geo cov=100.0 places=2 reports=Revenue From Contracts With Customers (Disaggregation of Revenue ) (Details) (R68.htm), Segment Reporting and Geographic
- **KMB** (Consumer Staples): source=xbrl_segment cov=100.0 places=2 reports=
- **KKR** (Financials): source=xbrl_geo cov=100.0 places=3 reports=
- **LHX** (Industrials): source=xbrl_geo cov=100.0 places=2 reports=BUSINESS SEGMENTS - Disaggregation of Revenue (Details) (R101.htm), BUSINESS SEGMENTS - Geographic Information (Details)
- **MLM** (Materials): source=xbrl_geo cov=100.0 places=2 reports=
- **MET** (Financials): source=xbrl_geo cov=100.0 places=3 reports=
- **OXY** (Energy): source=xbrl_geo cov=100.0 places=3 reports=REVENUE - Disaggregation Of Revenue (Details) (R53.htm), INDUSTRY SEGMENTS AND GEOGRAPHIC AREAS (R24.htm), INDUSTRY SEGM
- **PLD** (Real Estate): source=xbrl_geo cov=100.0 places=4 reports=
- **SBAC** (Real Estate): source=xbrl_segment cov=100.0 places=2 reports=
- **SRE** (Utilities): source=xbrl_geo cov=100.0 places=2 reports=REVENUES - DISAGGREGATION OF REVENUE (Details) (R81.htm)
- **SN** (Consumer Discretionary): source=xbrl_geo cov=100.0 places=2 reports=Summary of Significant Accounting Policies - Disaggregation of Revenue (Details) (R53.htm)
- **SKYD** (Communication Services): source=xbrl_geo cov=100.0 places=2 reports=REVENUES - Schedule of Disaggregation of Revenue (Details) (R75.htm)
- **TJX** (Consumer Discretionary): source=xbrl_segment cov=100.0 places=2 reports=
- **VTRS** (Health Care): source=xbrl_geo cov=100.0 places=2 reports=Revenue Recognition and Accounts Receivable Revenue Disaggregation (Details) (R51.htm), Revenue Recognition and Accounts
- **VMC** (Materials): source=xbrl_geo cov=100.0 places=2 reports=REVENUES - Revenues by Geographic Market (Details) (R61.htm)
- **YUM** (Consumer Discretionary): source=xbrl_geo cov=100.0 places=2 reports=

## FilingSummary geo report, parse failed (53)

- **APO**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segments - Schedule of Revenue from External Customers by Geographic Areas (Details) (R167.htm)
- **BRK.B**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Business segment data - Insurance premiums by geographic area (Detail) (R139.htm)
- **BIIB**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segment Information - Geographic Information (Details) (R167.htm)
- **BX**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Summary of Revenue from External Customers by Geographic Areas (Detail) (R114.htm)
- **CB**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segment Information (Net Premiums Earned By Geographic Region) (Details) (R152.htm)
- **DAL**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue Recognition - Revenue by Geographic Region (Details) (R50.htm)
- **GRMN**: reason=sum_over detail=FilingSummary named 7 reports; none parsed | Revenue - Schedule of Revenue Disaggregated (Details) (R41.htm), Segment Information and Geographic Data - Schedule of Net Sales, Property and Equipment, and Net Assets by Geographic Area (Details) (R68.htm), Segment Information and Geographic Data - Schedule of Net Sales, Property and Equipment, and Net Assets by Geographic Area (Parenthetical) (Details) (R69.htm), Segment Information and Geographic Data - Schedule of Net Sales (Revenue), Gross Profit, and Operating Income (Details) (R67.htm), Segment Information and Geographic Data (R23.htm), Segment Information and Geographic Data (Tables) (R34.htm), Segment Information and Geographic Data - Additional Information (Details) (R66.htm)
- **MCHP**: reason=coverage_low detail=FilingSummary named 4 reports; none parsed | Geographic and Segment Information - Net Sales and Gross Profit (Details) (R45.htm), Geographic and Segment Information (R11.htm), Geographic and Segment Information (Tables) (R29.htm), Geographic and Segment Information - Narrative (Details) (R44.htm)
- **UAL**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | REVENUE RECOGNITION - Schedule of Operating Revenue by Geographic Region (Details) (R49.htm)
- **LNT**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Disaggregation of Revenues (Details) (R81.htm)
- **ALL**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Investments - Schedule of Principal Geographic Distribution of Municipal Bond Issuers Exceeding 5% of the Portfolio (Details) (R95.htm)
- **AEE**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segment Information (Disaggregation of Revenues) (Details) (R121.htm)
- **AEP**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | REVENUE FROM CONTRACTS WITH CUSTOMERS - Disaggregation of Revenue (Details) (R247.htm)
- **ATO**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue and Accounts Receivable - Schedule of Disaggregation of Revenue (Details) (R57.htm)
- **BXP**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segment Information (Schedule Of Segment Reporting By Geographic Area And Property Type) (Details) (R89.htm)
- **CHTR**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenues - Disaggregation of Revenues (Details) (R77.htm)
- **CMS**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue (Disaggregation of Revenue) (Details) (R120.htm)
- **FIX**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue from Contracts with Customers - Disaggregation of Revenue (Details) (R48.htm)
- **ED**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue Recognition - Schedule of Disaggregation of Revenue (Details) (R137.htm)
- **CVS**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Significant Accounting Policies - Disaggregation of Revenue (Details) (R54.htm)
- **FANG**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | REVENUE FROM CONTRACTS WITH CUSTOMERS - Schedule of Disaggregation of Revenue (Details) (R49.htm)
- **DLTR**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segments and Disaggregated Revenue - Disaggregation of Revenue (Details) (R76.htm)
- **DTE**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue (Disaggregation of Revenue By Segment) (Details) (R78.htm)
- **DUK**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue (Disaggregation of Revenue) (Details) (R178.htm)
- **EQT**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue from Contracts with Customers - Schedule of Disaggregation of Revenue (Details) (R63.htm)
- **ERIE**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue - Disaggregation of Revenue by Performance Obligation (Details) (R51.htm)
- **ESS**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenues - Schedule of Disaggregation of Revenue (Details) (R64.htm)
- **EG**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | SEGMENT REPORTING - Schedule of Gross Written Premium by Geographic Region (Details) (R79.htm)
- **FE**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | REVENUE - Schedule of Disaggregation of Revenue (Details) (R63.htm)
- **FISV**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue Recognition - Disaggregation of Revenue (Details) (R63.htm)
- **HCA**: reason=parse_empty detail=FilingSummary named 4 reports; none parsed | Segment and Geographic Information - Schedule Of Geographic Distributions Of Revenues, Salaries And Benefits, Supplies, Other Operating Expenses, Equity In Earnings Of Affiliates, Adjusted Segment EBITDA, Depreciation And Amortization, Assets And Goodwill And Other Intangible Assets (Detail) (R72.htm), Segment and Geographic Information (R25.htm), Segment and Geographic Information (Tables) (R37.htm), Segment and Geographic Information - Additional Information (Detail) (R71.htm)
- **DOC**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Concentration of Credit Risk - Schedule of Geographical Concentration of Credit Risk (Details) (R123.htm)
- **ICE**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segment Reporting - Schedule of Segment Information by Geography (Details) (R120.htm)
- **JKHY**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Disaggregation of Revenue (Details) (R42.htm)
- **L**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue from Contracts with Customers - Disaggregation of Revenues (Details) (R121.htm)
- **MOS**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Disaggregation of Revenue and Long Lived Assets (Details) (R108.htm)
- **NKE**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | REVENUES - Schedule of Disaggregation of Revenue (Details) (R74.htm)
- **NI**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue Recognition (Disaggregation of Revenue) (Details) (R62.htm)
- **NSC**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Railway Operating Revenues - Disaggregation of Revenues (Details) (R52.htm)
- **ORLY**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | REVENUE (Disaggregation of Revenue) (Details) (R77.htm)
- **PNW**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue - Schedule of Disaggregation of Revenue (Details) (R71.htm)
- **PPL**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Disaggregation of Revenue (Details) (R60.htm)
- **PEG**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenues - Disaggregation of Revenues (Details) (R66.htm)
- **O**: reason=parse_empty detail=FilingSummary named 5 reports; none parsed | Segment and Geographic Information - Schedule of Disaggregation of Revenue by Segment (Details) (R120.htm), Segment and Geographic Information (R27.htm), Segment and Geographic Information (Tables) (R52.htm), Segment and Geographic Information - Narrative (Details) (R118.htm), Segment and Geographic Information - Schedule of Income and Comprehensive Income (Details) (R119.htm)
- **RSG**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue - Schedule of Disaggregation of Revenue (Details) (R106.htm)
- **HOOD**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | REVENUES - Revenue Disaggregated by Revenue Sources (Details) (R50.htm)
- **ROST**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Summary of Significant Accounting Policies (Schedule of Disaggregation of Revenue) (Details) (R40.htm)
- **RCL**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue - Schedule of Disaggregation of Revenue (Details) (R48.htm)
- **SPG**: reason=parse_empty detail=FilingSummary named 4 reports; none parsed | Segments and Geographic Locations (R18.htm), Segments and Geographic Locations (Tables) (R35.htm), Segments and Geographic Locations (Details) (R75.htm), Segments and Geographic Locations - Reconciliation (Details) (R76.htm)
- **TMUS**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue from Contracts with Customers - Schedule of Disaggregation of Revenue (Details) (R87.htm)
- **TYL**: reason=parse_empty detail=FilingSummary named 4 reports; none parsed | DISAGGREGATION OF REVENUE (R11.htm), DISAGGREGATION OF REVENUE (Tables) (R35.htm), DISAGGREGATION OF REVENUE - Additional Information (Details) (R57.htm), DISAGGREGATION OF REVENUE - Schedule of Disaggregation of Revenue (Details) (R58.htm)
- **TSN**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Segment Reporting Disaggregation of Revenue (By Segment and Distribution Channel) (Details) (R97.htm)
- **VST**: reason=parse_empty detail=FilingSummary named 1 reports; none parsed | Revenue - Schedule of Disaggregation of Revenue (Details) (R62.htm)
