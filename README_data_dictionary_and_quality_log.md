# COM748 integrated dataset: data dictionary and data-quality log

Prepared 16 November 2026 with `prepare_data.py` (included). Covers six English cities, calendar years 2022 to 2024.

## Files

| File | Rows | What it is |
| --- | --- | --- |
| DimCity.csv | 6 | One row per city |
| DimYear.csv | 3 | One row per year |
| DimOffenceGroup.csv | 23 | One row per offence subgroup |
| FactCrime.csv | 414 | Recorded offences by city, year and offence subgroup |
| FactTourismPopulation.csv | 18 | International visits, visitor nights and resident population by city and year |

Relationships in Power BI (all one-to-many, single direction, from dimension to fact):
DimCity[CityKey] to FactCrime[CityKey] and FactTourismPopulation[CityKey];
DimYear[Year] to FactCrime[Year] and FactTourismPopulation[Year];
DimOffenceGroup[OffenceKey] to FactCrime[OffenceKey].

## Data dictionary

| Table | Field | Type | Description | Source |
| --- | --- | --- | --- | --- |
| DimCity | CityKey | Whole number | Identifier, 1 to 6 | Created |
| DimCity | City | Text | City name | Created |
| DimCity | Region | Text | English region | ONS |
| DimCity | PoliceForce | Text | Force(s) policing the city | Home Office |
| DimCity | ONSCode | Text | ONS area code used for population | ONS |
| DimCity | Latitude, Longitude | Decimal | City-centre coordinates for the map | Created |
| DimYear | Year | Whole number | Calendar year | Created |
| DimYear | TourismDataStatus | Text | Status of the tourism estimate for that year | VisitBritain |
| DimYear | MethodChangeFlag | Whole number | 1 for 2024 (survey method change), otherwise 0 | VisitBritain |
| DimOffenceGroup | OffenceKey | Whole number | Identifier, 1 to 23 | Created |
| DimOffenceGroup | OffenceGroup | Text | Home Office offence group (9 groups) | Home Office |
| DimOffenceGroup | OffenceSubgroup | Text | Home Office offence subgroup (23 in use) | Home Office |
| DimOffenceGroup | OffenceCategory | Text | Acquisitive (theft, robbery), Violent (violence against the person, sexual offences) or Other | Created |
| FactCrime | Offences | Whole number | Police recorded offences in the calendar year | Home Office CSP open data table, updated 22 Oct 2026 |
| FactTourismPopulation | Intl_Visits | Whole number | Inbound international overnight visits in the calendar year | VisitBritain, Detailed towns data 2009–2024 (International Passenger Survey) |
| FactTourismPopulation | IPS_Sample | Whole number | Number of survey interviews behind the visits estimate | Same |
| FactTourismPopulation | Residents | Whole number | Mid-year resident population | ONS mid-year estimates, mid-2022, mid-2023, mid-2024 |
| FactTourismPopulation | Intl_Nights | Whole number | Nights spent by inbound international staying visitors in the calendar year. London exact; other cities estimated (see log item 12) | VisitBritain, Regional Spread by Year 2002–2024 pivot (revised), sheet 'Regional Spread by Market data' (IPS) |

## Data-quality log

| # | Issue | What was found | Action taken |
| --- | --- | --- | --- |
| 1 | Crime is published by financial-year quarter | Tourism is by calendar year | Calendar years rebuilt: January–March from quarter 4 of the previous financial year, plus quarters 1–3. Every city-year has all four quarters |
| 2 | City definition | Crime is published by Community Safety Partnership (CSP) | Manchester, Birmingham, Liverpool, Bristol and Leeds each map to one CSP of the same name. London is Greater London: all Metropolitan Police CSPs plus City of London |
| 3 | Unassigned Metropolitan Police offences | Offences not allocated to a borough: 0.4% of the London total in 2022 and 2023, rising to 4.4% in 2024 | Included in London, because the whole force area lies inside Greater London. Excluding them would understate 2024 |
| 4 | Manchester Airport | Published as a separate CSP; 1.5% to 1.9% of the Manchester total | Included in Manchester, because the airport lies within the Manchester local authority |
| 5 | Unassigned offences in the other five forces | Share of each force total, 2022–2024: West Midlands 1.8–2.7%; Avon and Somerset 1.2–1.4%; Greater Manchester 0.3–0.6%; Merseyside 0.1%; West Yorkshire under 0.1% | Excluded, because they cannot be attributed to a city. City totals for these five cities are therefore slightly understated |
| 6 | Fraud | Recorded nationally by Action Fraud and not in the CSP table | Not included; stated as a limitation |
| 7 | Legacy burglary subgroups | "Domestic burglary" and "Non-domestic burglary" contain no offences in 2022–2024 | Removed, leaving 23 subgroups |
| 8 | Negative counts | The source warns that quarterly counts can be negative | None remain at city, year and subgroup level |
| 9 | Tourism units | Source values are in thousands of visits | Multiplied by 1,000. London totals match the published figures (20.28 million in 2023) |
| 10 | Small survey samples | Interviews per city-year: London 17,301–19,827; Manchester 1,062–1,516; Birmingham 857–960; Liverpool 658–929; Bristol 417–674; Leeds 239–272 | Sample size kept as a field so the dashboard can show it. Estimates for Leeds and Bristol carry the widest uncertainty |
| 11 | 2024 tourism estimates | Official statistics in development after a survey method change | Flagged in DimYear |
| 12 | Visitor nights | The towns workbook contains visits and sample sizes only, with no nights | Resolved with the VisitBritain regional file. London: nights for the London region, taken directly (exact, because London region = Greater London). Other cities: city visits × the average nights per visit of their IPS region (Manchester and Liverpool: North West; Birmingham: West Midlands; Bristol: South West; Leeds: Yorkshire). This assumes city visitors stay as long as the regional average. It is an estimate and must be stated as an assumption |
| 13 | Population geography | London taken from the ONS region row | Checked: equals the sum of the 33 London local authorities in all three years |
| 14 | Boundary mismatch | Survey respondents name the town visited; crime and population use local authority boundaries | Cannot be corrected; stated as a limitation |
| 15 | London visits, 2024 | The revised regional file gives 20.70m London visits in 2024; the towns file gives 20.95m (1.2% higher). 2022 and 2023 agree exactly | Kept the towns-file visits for consistency with the other cities. Noted as a vintage difference |
| 16 | International visitors only | IPS covers overseas residents only. Domestic overnight trips, day visits and commuters are not included in the visitor-adjusted population | Limitation. The visitor-adjusted rate is therefore a lower bound on the true ambient-population adjustment |
