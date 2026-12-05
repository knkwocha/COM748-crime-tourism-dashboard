"""COM748 data preparation: builds the five star-schema tables for Power BI.

Sources (paths passed on the command line):
  1. Home Office police recorded crime CSP open data table (.ods)
  2. VisitBritain 'Detailed towns data 2009-2024' (.xlsx), International Passenger Survey
  3. ONS mid-year population estimates, mid-2022, mid-2023, mid-2024 (.xlsx)
  4. VisitBritain 'Regional Spread by Year 2002-2024 pivot (revised)' (.xlsx), used for visitor nights

Usage:
  python prepare_data.py CRIME.ods TOWNS.xlsx MYE22.xlsx MYE23.xlsx MYE24.xlsx REGIONAL.xlsx OUTPUT_DIR
"""
import collections, csv, os, sys, zipfile
import openpyxl
import pandas as pd
from lxml import etree

YEARS = [2022, 2023, 2024]

# City definitions. London = Greater London (32 boroughs + City of London).
CITIES = pd.DataFrame([
    # key, city, region, police force(s), ONS code, IPS town label, lat, long
    (1, "London", "London", "Metropolitan Police; City of London Police", "E12000007", "London Greater London", 51.5074, -0.1278),
    (2, "Manchester", "North West", "Greater Manchester Police", "E08000003", "Manchester Greater Manchester", 53.4808, -2.2426),
    (3, "Birmingham", "West Midlands", "West Midlands Police", "E08000025", "Birmingham West Midlands", 52.4862, -1.8904),
    (4, "Liverpool", "North West", "Merseyside Police", "E08000012", "Liverpool Merseyside", 53.4084, -2.9916),
    (5, "Bristol", "South West", "Avon and Somerset Police", "E06000023", "Bristol Bristol UA", 51.4545, -2.5879),
    (6, "Leeds", "Yorkshire and The Humber", "West Yorkshire Police", "E08000035", "Leeds West Yorkshire", 53.8008, -1.5491),
], columns=["CityKey", "City", "Region", "PoliceForce", "ONSCode", "IPSTown", "Latitude", "Longitude"])

# Which Community Safety Partnership (CSP) rows make up each city: (force, csp) -> city.
def city_of(force, csp):
    if force in ("Metropolitan Police", "London, City of"):
        return "London"          # all Met CSPs incl. 'Unassigned Metropolitan Police' + City of London
    return {
        ("Greater Manchester", "Manchester"): "Manchester",
        ("Greater Manchester", "Manchester Airport"): "Manchester",   # airport lies within Manchester LA
        ("West Midlands", "Birmingham"): "Birmingham",
        ("Merseyside", "Liverpool"): "Liverpool",
        ("Avon and Somerset", "Bristol, City of"): "Bristol",
        ("West Yorkshire", "Leeds"): "Leeds",
    }.get((force, csp))

CATEGORY = {"Theft offences": "Acquisitive", "Robbery": "Acquisitive",
            "Violence against the person": "Violent", "Sexual offences": "Violent"}

T = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
O = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"

def ods_rows(content_xml):
    """Stream rows from a very large ODS content.xml without loading it into memory."""
    sheet = None
    for ev, el in etree.iterparse(content_xml, events=("start", "end"), huge_tree=True):
        if ev == "start" and el.tag == T + "table":
            sheet = el.get(T + "name")
        elif ev == "end" and el.tag == T + "table-row":
            out = []
            for c in el:
                if c.tag not in (T + "table-cell", T + "covered-table-cell"):
                    continue
                rep = int(c.get(T + "number-columns-repeated", "1"))
                v = c.get(O + "value")
                if v is None:
                    v = "".join(c.itertext())
                if rep > 50 and v == "":
                    rep = 1
                out.extend([v] * rep)
            yield sheet, out
            el.clear()
            while el.getprevious() is not None:
                del el.getparent()[0]

def load_crime(ods_path, workdir):
    """Aggregate offence counts by financial year, quarter, force, CSP, group, subgroup."""
    cache = os.path.join(workdir, "crime_agg.csv")
    if not os.path.exists(cache):
        with zipfile.ZipFile(ods_path) as z:
            z.extract("content.xml", workdir)
        agg = collections.Counter()
        for sheet, r in ods_rows(os.path.join(workdir, "content.xml")):
            if sheet in ("Cover_sheet", "Notes") or len(r) < 9 or r[0] == "Financial Year":
                continue
            try:
                agg[(r[0], r[1], r[2], r[3], r[5], r[6])] += float(r[8])
            except ValueError:
                continue
        with open(cache, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["fy", "q", "force", "csp", "group", "subgroup", "count"])
            for k, v in agg.items():
                w.writerow(list(k) + [v])
    c = pd.read_csv(cache, dtype={"q": int})
    # Financial-year quarter -> calendar year. Q1 Apr-Jun, Q2 Jul-Sep, Q3 Oct-Dec, Q4 Jan-Mar.
    start = c.fy.str[:4].astype(int)
    c["Year"] = start.where(c.q < 4, start + 1)
    c["City"] = [city_of(f, s) for f, s in zip(c.force, c.csp)]
    return c

def load_tourism(path):
    ws = openpyxl.load_workbook(path, read_only=True)["Data"]
    it = ws.iter_rows(values_only=True)
    header = next(it)
    df = pd.DataFrame(list(it), columns=header)
    df["Towns"] = df["Towns"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df.merge(CITIES[["City", "IPSTown"]], left_on="Towns", right_on="IPSTown")
    g = df[df.Year.isin(YEARS)].groupby(["City", "Year"]).agg(v=("weight_sum", "sum"), s=("sample", "sum")).reset_index()
    g["Intl_Visits"] = (g.v * 1000).round().astype(int)     # source is in thousands
    g["IPS_Sample"] = g.s.astype(int)
    return g[["City", "Year", "Intl_Visits", "IPS_Sample"]]

def load_population(paths):
    out = []
    for year, p in zip(YEARS, paths):
        rows = list(openpyxl.load_workbook(p, read_only=True)["MYE2 - Persons"].iter_rows(values_only=True))
        h = next(i for i, r in enumerate(rows) if r and r[0] == "Code")
        for r in rows[h + 1:]:
            if r[0] in set(CITIES.ONSCode):
                out.append((r[0], year, int(r[3])))
    return pd.DataFrame(out, columns=["ONSCode", "Year", "Residents"]).merge(CITIES[["City", "ONSCode"]])[["City", "Year", "Residents"]]

# IPS region used for each city's average length of stay (nights per visit).
IPS_REGION = {"London": "london", "Manchester": "north west", "Liverpool": "north west",
              "Birmingham": "west midlands", "Bristol": "south west", "Leeds": "yorkshire"}

def add_nights(tp, regional_path):
    """London: nights for the London region (exact, London = Greater London).
    Other cities: city visits x the average length of stay of the city's IPS region (estimate)."""
    r = pd.read_excel(regional_path, sheet_name="Regional Spread by Market data")
    r["area"] = r.area.str.strip().str.lstrip("*").str.lower()
    r = r[r.year.isin(YEARS)].groupby(["area", "year"])[["visits_sum", "nights_sum"]].sum().reset_index()
    r["los"] = r.nights_sum / r.visits_sum
    out = []
    for _, row in tp.iterrows():
        reg = r[(r.area == IPS_REGION[row.City]) & (r.year == row.Year)].iloc[0]
        if row.City == "London":
            out.append(round(reg.nights_sum * 1000))          # source is in thousands
        else:
            out.append(round(row.Intl_Visits * reg.los))
    tp = tp.copy()
    tp["Intl_Nights"] = out
    return tp

def main(crime, towns, m22, m23, m24, regional, outdir):
    os.makedirs(outdir, exist_ok=True)
    c = load_crime(crime, ".")   # intermediate files are written to the current folder
    c = c[c.City.notna() & c.Year.isin(YEARS)]
    # Drop legacy subgroups that hold no offences in the study period (pre-2017 burglary classes).
    live = c.groupby("subgroup")["count"].sum()
    c = c[c.subgroup.isin(live[live != 0].index)]

    dim_off = (c[["group", "subgroup"]].drop_duplicates().sort_values(["group", "subgroup"]).reset_index(drop=True))
    dim_off.insert(0, "OffenceKey", dim_off.index + 1)
    dim_off["OffenceCategory"] = dim_off.group.map(CATEGORY).fillna("Other")
    dim_off = dim_off.rename(columns={"group": "OffenceGroup", "subgroup": "OffenceSubgroup"})

    fact_crime = (c.groupby(["City", "Year", "group", "subgroup"])["count"].sum().reset_index()
                  .merge(CITIES[["CityKey", "City"]])
                  .merge(dim_off, left_on=["group", "subgroup"], right_on=["OffenceGroup", "OffenceSubgroup"]))
    fact_crime["Offences"] = fact_crime["count"].round().astype(int)
    fact_crime = fact_crime[["CityKey", "Year", "OffenceKey", "Offences"]].sort_values(["CityKey", "Year", "OffenceKey"])

    tp = load_tourism(towns).merge(load_population([m22, m23, m24]), on=["City", "Year"]).merge(CITIES[["CityKey", "City"]])
    tp = add_nights(tp, regional)
    fact_tp = tp[["CityKey", "Year", "Intl_Visits", "IPS_Sample", "Residents", "Intl_Nights"]].sort_values(["CityKey", "Year"])

    dim_year = pd.DataFrame({"Year": YEARS,
                             "TourismDataStatus": ["Official statistics", "Official statistics", "Official statistics in development"],
                             "MethodChangeFlag": [0, 0, 1]})

    CITIES.drop(columns=["IPSTown"]).to_csv(os.path.join(outdir, "DimCity.csv"), index=False)
    dim_year.to_csv(os.path.join(outdir, "DimYear.csv"), index=False)
    dim_off.to_csv(os.path.join(outdir, "DimOffenceGroup.csv"), index=False)
    fact_crime.to_csv(os.path.join(outdir, "FactCrime.csv"), index=False)
    fact_tp.to_csv(os.path.join(outdir, "FactTourismPopulation.csv"), index=False)
    return c, fact_crime, fact_tp, dim_off

if __name__ == "__main__":
    main(*sys.argv[1:8])
