import pandas as pd

from green_stock.config import PROJECT_ROOT

GREEN_REFS = PROJECT_ROOT / "references" / "green"

# Sector groups by NACE code prefix (D75). The longest matching prefix wins.
SECTOR_GROUPS = {
    "Energy": ["B05", "B06", "B09.1", "C19", "G46.71", "G47.30"],
    "Utilities": ["D", "E"],
    "Materials": ["B07", "B08", "C16", "C17", "C20", "C22", "C23", "C24"],
    "Industrials": ["C25", "C26", "C27", "C28", "C29", "C30", "C33", "F", "H", "N"],
    "Consumer": ["C10", "C11", "C12", "C13", "C14", "C15", "C31", "C32", "G", "I"],
    "Health": ["C21", "M72", "Q"],
    "Technology and telecoms": ["J"],
    "Financials and property": ["K", "L"],
}
NEAR_TERM_VALUES = {"none", "WB2C", "1.5C"}
NET_ZERO_VALUES = {"yes", "no"}
SEGMENT_TOLERANCE = 0.02

# Gas and nuclear activities added by Delegated Regulation 2022/1214 do not count (D77).
EXCLUDED_ACTIVITIES = {"4.26", "4.27", "4.28", "4.29", "4.30", "4.31"}


def sector_group(nace_code):
    matches = [(len(prefix), group) for group, prefixes in SECTOR_GROUPS.items()
               for prefix in prefixes if str(nace_code).startswith(prefix)]
    return max(matches)[1] if matches else None


def fx_year(fy_end):
    # The calendar year holding most of the financial year (D75); a June year end
    # splits 6 and 6, and goes to the year it ends in.
    return fy_end.year if fy_end.month >= 6 else fy_end.year - 1


def load_collected(folder=GREEN_REFS):
    text = {"page": "string", "revenue_page": "string", "emissions_page": "string",
            "sbti_page": "string", "taxonomy_activity": "string", "reconciling": "string"}
    return {
        "companies": pd.read_csv(folder / "companies.csv", dtype=text),
        "reports": pd.read_csv(folder / "reports.csv", dtype=text,
                               parse_dates=["fy_end", "published"]),
        "segments": pd.read_csv(folder / "segments.csv", dtype=text, parse_dates=["fy_end"]),
        "fx": pd.read_csv(folder / "fx_annual.csv"),
        "log": pd.read_csv(folder / "collection_log.csv", parse_dates=["fy_end", "date"]),
    }


def check_collected(companies, reports, segments, fx):
    problems = []
    key = ["company_id", "fy_end"]

    for name, table, columns in [("companies", companies, ["company_id"]),
                                 ("reports", reports, key),
                                 ("segments", segments, key + ["segment"]),
                                 ("fx_annual", fx, ["year", "currency"])]:
        if table.duplicated(columns).any():
            problems.append(f"{name}: duplicate rows")

    for name, table, columns in [("companies", companies, ["document", "page"]),
                                 ("reports", reports, ["document", "revenue_page"]),
                                 ("segments", segments, ["page"]),
                                 ("fx_annual", fx, ["source"])]:
        if table[columns].isna().any().any():
            problems.append(f"{name}: a row has no source")
    has_emissions = reports[["scope1_t", "scope2_location_t"]].notna().any(axis=1)
    if (has_emissions & reports["emissions_page"].isna()).any():
        problems.append("reports: emissions without a page")
    has_sbti = reports["sbti_near_term"] != "none"
    if (has_sbti & reports["sbti_page"].isna()).any():
        problems.append("reports: SBTi status without a page")

    if companies["nace_code"].map(sector_group).isna().any():
        problems.append("companies: a NACE code is not in any sector group")
    if not set(reports["company_id"]) <= set(companies["company_id"]):
        problems.append("reports: a company is missing from companies")

    reconciling = segments["reconciling"] == "yes"
    if not (reconciling | segments["reconciling"].isna()).all():
        problems.append("segments: reconciling must be yes or blank")
    if (reconciling & segments["taxonomy_activity"].notna()).any():
        problems.append("segments: a reconciling row has a Taxonomy activity")
    if segments["taxonomy_activity"].isin(EXCLUDED_ACTIVITIES).any():
        problems.append("segments: Taxonomy activities 4.26 to 4.31 do not count")

    figures = pd.concat([reports[["revenue_m", "scope1_t", "scope2_location_t"]].stack(),
                         segments.loc[~reconciling, "revenue_m"]])
    if (figures < 0).any():
        problems.append("a revenue or emissions figure is negative")

    lag = reports["published"] - reports["fy_end"]
    if ((lag <= pd.Timedelta(0)) | (reports["published"] > reports["fy_end"]
                                    + pd.DateOffset(months=12))).any():
        problems.append("reports: published date not within 12 months after the year end")

    if not reports["sbti_near_term"].isin(NEAR_TERM_VALUES).all():
        problems.append("reports: sbti_near_term not one of none, WB2C, 1.5C")
    if not reports["sbti_net_zero"].isin(NET_ZERO_VALUES).all():
        problems.append("reports: sbti_net_zero not yes or no")

    totals = segments.groupby(key)["revenue_m"].sum()
    joined = reports.set_index(key)["revenue_m"].to_frame("revenue").join(totals.rename("segments"))
    has_revenue = joined["revenue"].notna()
    if (has_revenue & joined["segments"].isna()).any():
        problems.append("reports: a company-year has no segments")
    if (~has_revenue & joined["segments"].notna()).any():
        problems.append("segments: a company-year without revenue has segments")
    if ((joined["segments"] - joined["revenue"]).abs() > SEGMENT_TOLERANCE * joined["revenue"]).any():
        problems.append("segments: do not sum to within 2% of revenue")
    if not segments.set_index(key).index.isin(joined.index).all():
        problems.append("segments: a company-year is missing from reports")

    foreign = reports[reports["currency"] != "GBP"]
    needed = set(zip(foreign["fy_end"].map(fx_year), foreign["currency"]))
    if not needed <= set(zip(fx["year"], fx["currency"])):
        problems.append("fx_annual: a currency-year has no rate")

    return problems


def main():
    collected = load_collected()
    problems = check_collected(collected["companies"], collected["reports"],
                               collected["segments"], collected["fx"])
    print(len(collected["reports"]), "company-years for",
          collected["companies"]["company_id"].nunique(), "companies")
    print("\n".join(problems) if problems else "All checks passed")


if __name__ == "__main__":
    main()
