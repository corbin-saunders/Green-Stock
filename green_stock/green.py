import numpy as np
import pandas as pd

from green_stock.config import PROJECT_ROOT
from green_stock.sbti import target_points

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

# Green score (D72, D73, D87).
INTENSITY_FULL = 10      # t/£m scoring 100
INTENSITY_ZERO = 1000    # t/£m scoring 0
CASE_PENALTY = 25
CASE_WINDOW_YEARS = 3
MIN_SUBSCORES = 3
MIN_PEERS = 3
REPORT_LIFE_MONTHS = 24
FIRST_MONTH = "2019-01-01"
RATING_BANDS = [(80, "A"), (60, "B"), (40, "C"), (20, "D"), (0, "E")]  # lower edges
DATING_CHECK_LIMIT = 0.10
SUBSCORES = ["emissions_score", "targets_score", "controversies_score", "green_revenue_score"]


def sector_group(nace_code):
    matches = [(len(prefix), group) for group, prefixes in SECTOR_GROUPS.items()
               for prefix in prefixes if str(nace_code).startswith(prefix)]
    return max(matches)[1] if matches else None


def fx_year(fy_end):
    # The calendar year holding most of the financial year (D75); a June year end
    # splits 6 and 6, and goes to the year it ends in.
    return fy_end.year if fy_end.month >= 6 else fy_end.year - 1


def intensity_score(intensity):
    span = np.log10(INTENSITY_ZERO) - np.log10(INTENSITY_FULL)
    with np.errstate(divide="ignore"):
        score = 100 * (np.log10(INTENSITY_ZERO) - np.log10(intensity)) / span
    return np.clip(score, 0, 100)


def rating(total):
    if pd.isna(total):
        return None
    return next(band for edge, band in RATING_BANDS if total >= edge)


def company_year_inputs(reports, segments, fx):
    rates = fx.set_index(["year", "currency"])["gbp_per_unit"]
    rate = [1.0 if currency == "GBP" else rates[(fx_year(fy_end), currency)]
            for fy_end, currency in zip(reports["fy_end"], reports["currency"])]
    revenue_gbp = reports["revenue_m"] * rate

    eligible = segments[segments["taxonomy_activity"].notna() & (segments["reconciling"] != "yes")]
    green_m = eligible.groupby(["company_id", "fy_end"])["revenue_m"].sum().rename("green_m")
    green_m = reports.join(green_m, on=["company_id", "fy_end"])["green_m"].fillna(0)

    inputs = reports[["company_id", "fy_end", "published"]].copy()
    inputs["intensity"] = (reports["scope1_t"] + reports["scope2_location_t"]) / revenue_gbp
    inputs["green_share"] = (green_m / reports["revenue_m"]).clip(upper=1)
    inputs["emissions_score"] = intensity_score(inputs["intensity"])
    inputs["targets_score"] = [target_points(near, net_zero == "yes") for near, net_zero
                               in zip(reports["sbti_near_term"], reports["sbti_net_zero"])]
    inputs["green_revenue_score"] = 100 * inputs["green_share"]
    return inputs


def in_force(inputs, months):
    grid = pd.MultiIndex.from_product([inputs["company_id"].unique(), months],
                                      names=["company_id", "month"]).to_frame(index=False)
    found = pd.merge_asof(grid.sort_values("month"), inputs.sort_values("published"),
                          left_on="month", right_on="published", by="company_id",
                          allow_exact_matches=False)
    current = found["month"] < found["fy_end"] + pd.DateOffset(months=REPORT_LIFE_MONTHS)
    return found[current].reset_index(drop=True)


def controversy_scores(events, company_ids, months):
    rows = []
    for month in months:
        start = month - pd.DateOffset(years=CASE_WINDOW_YEARS)
        recent = events[(events["date"] >= start) & (events["date"] < month)]
        counts = recent.groupby("company_id").size()
        for company_id in company_ids:
            cases = int(counts.get(company_id, 0))
            rows.append((company_id, month, cases, max(0, 100 - CASE_PENALTY * cases)))
    return pd.DataFrame(rows, columns=["company_id", "month", "cases", "controversies_score"])


def monthly_scores(inputs, events, companies, months):
    key = ["company_id", "month"]
    grid = pd.MultiIndex.from_product([companies["company_id"], months],
                                      names=key).to_frame(index=False)
    scores = (grid.merge(in_force(inputs, months), on=key, how="left")
                  .merge(controversy_scores(events, companies["company_id"], months), on=key))
    scores["subscores"] = scores[SUBSCORES].notna().sum(axis=1)
    scores["total"] = scores[SUBSCORES].mean(axis=1).where(scores["subscores"] >= MIN_SUBSCORES)

    groups = companies.set_index("company_id")["nace_code"].map(sector_group)
    scores["sector_group"] = scores["company_id"].map(groups)
    totals = scores.groupby(["month", "sector_group"])["total"]
    peers = totals.transform("count")
    scores["sector_rank"] = (100 * totals.rank(pct=True)).where(peers >= MIN_PEERS)
    scores["rating"] = scores["total"].map(rating)
    return scores.sort_values(key, ignore_index=True)


def nsm_dates(reports, nsm_filings):
    refs = reports["document"].str.extract(r"(NI-\d+)", expand=False)
    dated = nsm_filings.dropna(subset=["nsm_ref", "published"])
    lookup = dated.set_index(["company_id", "nsm_ref"])["published"]
    real = [lookup.get((company_id, ref), pd.NaT)
            for company_id, ref in zip(reports["company_id"], refs)]
    return pd.Series(pd.to_datetime(real), index=reports.index)


def dating_check(reports, nsm_filings, segments, fx, events, companies, months):
    real = nsm_dates(reports, nsm_filings)
    moved = real.notna() & (real != reports["published"])
    redated = reports.assign(published=real.where(moved, reports["published"]))

    rule = monthly_scores(company_year_inputs(reports, segments, fx), events, companies, months)
    nsm = monthly_scores(company_year_inputs(redated, segments, fx), events, companies, months)

    moved_years = reports.loc[moved, ["company_id", "fy_end"]].assign(moved=True)

    def uses_moved(scores):
        return scores.merge(moved_years, on=["company_id", "fy_end"], how="left")["moved"].notna()

    affected = uses_moved(rule) | uses_moved(nsm)
    differs = rule["rating"].fillna("none") != nsm["rating"].fillna("none")
    return differs[affected].mean(), int(affected.sum()), int(moved.sum())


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
        "nsm": pd.read_csv(folder / "nsm_filings.csv", parse_dates=["published"]),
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
