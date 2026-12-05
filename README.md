# Crime and Tourism Dashboard – Six English Cities (2022–2024)

COM748 MSc Computer Science research project, Ulster University.
Author: Kennedy Chimaobi Joshua Nkwocha (B01068289).

An interactive Power BI dashboard that combines Home Office police recorded crime, VisitBritain international tourism (International Passenger Survey) and ONS population data for London, Manchester, Birmingham, Liverpool, Bristol and Leeds. It shows crime rates per resident beside a visitor-adjusted rate that also counts international visitors.

## Contents

| Folder | What it holds |
| --- | --- |
| `data/` | The five cleaned tables loaded into Power BI (star schema) |
| `scripts/` | `prepare_data.py`, which rebuilds the five tables from the raw downloads |
| `dashboard/` | `COM748_Dashboard.pbix` (Power BI Desktop) |
| `docs/` | Data dictionary and quality log; screenshots of all six pages and the data model |
| `evaluation/` | Blank usability study forms (participant form and observer sheet) |

## Rebuilding the data

Download the raw files listed in `docs/README_data_dictionary_and_quality_log.md`, then run:

```
python scripts/prepare_data.py CRIME.ods TOWNS.xlsx MYE22.xlsx MYE23.xlsx MYE24.xlsx REGIONAL.xlsx data/
```

Requires Python 3 with pandas, openpyxl and lxml. Then open the .pbix file and click Refresh.

## Data sources

Home Office police recorded crime open data tables; VisitBritain "Detailed towns data 2009–2024" and "Regional Spread by Year 2002–2024 (revised)"; ONS mid-year population estimates 2022–2024. Home Office and ONS data are published under the Open Government Licence.
