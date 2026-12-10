import pandas as pd
import pytest

from green_stock.green import (check_collected, company_year_inputs, fx_year,
                               intensity_score, rating, sector_group, controversy_scores,
                               in_force, monthly_scores, dating_check)


def test_sector_group_takes_longest_prefix():
    assert sector_group("B06.1") == "Energy"
    assert sector_group("B09.1") == "Energy"
    assert sector_group("B07.2") == "Materials"
    assert sector_group("D35.1") == "Utilities"
    assert sector_group("B09.9") is None
    assert sector_group("G47.30") == "Energy"
    assert sector_group("G47.11") == "Consumer"


def test_fx_year_uses_calendar_year_holding_most_of_the_year():
    assert fx_year(pd.Timestamp("2024-12-31")) == 2024
    assert fx_year(pd.Timestamp("2025-06-30")) == 2025
    assert fx_year(pd.Timestamp("2025-03-31")) == 2024


def collected():
    companies = pd.DataFrame({"company_id": ["a"], "nace_code": ["C20.1"],
                              "document": ["AR 2024"], "page": ["10"]})
    reports = pd.DataFrame({
        "company_id": ["a"], "fy_end": pd.to_datetime(["2024-12-31"]),
        "published": pd.to_datetime(["2025-03-01"]), "document": ["AR 2024"],
        "currency": ["USD"], "revenue_m": [100.0], "revenue_page": ["50"],
        "scope1_t": [1000.0], "scope2_location_t": [500.0], "emissions_page": ["30"],
        "sbti_near_term": ["1.5C"], "sbti_net_zero": ["no"], "sbti_page": ["31"],
    })
    segments = pd.DataFrame({"company_id": ["a", "a"],
                             "fy_end": pd.to_datetime(["2024-12-31"] * 2),
                             "segment": ["X", "Y"], "revenue_m": [60.0, 40.5],
                             "taxonomy_activity": ["4.1", None], "page": ["55", "55"],
                             "reconciling": [None, None]})
    fx = pd.DataFrame({"year": [2024], "currency": ["USD"], "gbp_per_unit": [0.78],
                       "source": ["ECB"]})
    return {"companies": companies, "reports": reports, "segments": segments, "fx": fx}


def test_clean_tables_pass():
    assert check_collected(**collected()) == []


def set_value(table, column, value, row=0):
    def change(tables):
        tables[table].loc[row, column] = value
    return change


CASES = [
    (set_value("reports", "revenue_page", None), "reports: a row has no source"),
    (set_value("reports", "emissions_page", None), "reports: emissions without a page"),
    (set_value("reports", "scope1_t", -5.0), "a revenue or emissions figure is negative"),
    (set_value("reports", "published", pd.Timestamp("2026-02-01")),
     "reports: published date not within 12 months after the year end"),
    (set_value("reports", "published", pd.Timestamp("2024-12-31")),
     "reports: published date not within 12 months after the year end"),
    (set_value("segments", "revenue_m", 50.0), "segments: do not sum to within 2% of revenue"),
    (set_value("fx", "year", 2023), "fx_annual: a currency-year has no rate"),
    (set_value("companies", "nace_code", "B09.9"),
     "companies: a NACE code is not in any sector group"),
    (set_value("reports", "sbti_near_term", "2C"),
     "reports: sbti_near_term not one of none, WB2C, 1.5C"),
    (set_value("segments", "segment", "X", row=1), "segments: duplicate rows"),
        (set_value("segments", "taxonomy_activity", "4.29"),
     "segments: Taxonomy activities 4.26 to 4.31 do not count"),
    (set_value("segments", "reconciling", "no"), "segments: reconciling must be yes or blank"),
    (set_value("segments", "reconciling", "yes"),
     "segments: a reconciling row has a Taxonomy activity"),
]


@pytest.mark.parametrize("change, message", CASES)
def test_each_rule_catches_a_bad_row(change, message):
    tables = collected()
    change(tables)
    assert message in check_collected(**tables)


def test_reconciling_rows_may_be_negative():
    tables = collected()
    extra = pd.DataFrame({"company_id": ["a", "a"], "fy_end": pd.to_datetime(["2024-12-31"] * 2),
                          "segment": ["Z", "Share of joint ventures"], "revenue_m": [20.0, -20.0],
                          "taxonomy_activity": [None, None], "page": ["55", "55"],
                          "reconciling": [None, "yes"]})
    tables["segments"] = pd.concat([tables["segments"], extra], ignore_index=True)
    assert check_collected(**tables) == []
    tables["segments"].loc[3, "reconciling"] = None
    assert "a revenue or emissions figure is negative" in check_collected(**tables)


def test_blank_emissions_are_allowed():
    tables = collected()
    tables["reports"][["scope1_t", "scope2_location_t", "emissions_page"]] = None
    assert check_collected(**tables) == []


def test_blank_revenue_without_segments_is_allowed():
    tables = collected()
    tables["reports"]["revenue_m"] = None
    tables["segments"] = tables["segments"].iloc[0:0]
    assert check_collected(**tables) == []


def test_segments_need_revenue():
    tables = collected()
    tables["reports"]["revenue_m"] = None
    assert "segments: a company-year without revenue has segments" in check_collected(**tables)


def test_intensity_score_is_straight_on_a_log_scale():
    scores = intensity_score(pd.Series([5, 10, 100, 1000, 5000]))
    assert scores.tolist() == pytest.approx([100, 100, 50, 0, 0])


def test_rating_bands_include_their_lower_edge():
    assert [rating(total) for total in [80, 79.9, 20, 19.9]] == ["A", "B", "D", "E"]
    assert rating(None) is None


def test_company_year_inputs_convert_revenue_to_sterling():
    tables = collected()
    inputs = company_year_inputs(tables["reports"], tables["segments"], tables["fx"])
    assert inputs.loc[0, "intensity"] == pytest.approx(1500 / (100 * 0.78))
    assert inputs.loc[0, "green_revenue_score"] == pytest.approx(60)
    assert inputs.loc[0, "targets_score"] == 75


def test_green_share_is_capped_and_needs_revenue():
    tables = collected()
    tables["segments"].loc[0, "revenue_m"] = 150.0
    inputs = company_year_inputs(tables["reports"], tables["segments"], tables["fx"])
    assert inputs.loc[0, "green_revenue_score"] == 100
    tables["reports"]["revenue_m"] = float("nan")
    inputs = company_year_inputs(tables["reports"], tables["segments"], tables["fx"])
    assert inputs.loc[0, ["intensity", "green_revenue_score"]].isna().all()


def test_report_counts_from_the_month_after_it_is_published():
    inputs = pd.DataFrame({"company_id": ["a", "a"],
                           "fy_end": pd.to_datetime(["2022-12-31", "2023-12-31"]),
                           "published": pd.to_datetime(["2023-03-01", "2024-03-15"])})
    months = pd.to_datetime(["2023-03-01", "2023-04-01", "2024-04-01", "2025-12-01", "2026-01-01"])
    found = in_force(inputs, months).set_index("month")["fy_end"]
    assert pd.Timestamp("2023-03-01") not in found.index
    assert found[pd.Timestamp("2023-04-01")] == pd.Timestamp("2022-12-31")
    assert found[pd.Timestamp("2024-04-01")] == pd.Timestamp("2023-12-31")
    assert found[pd.Timestamp("2025-12-01")] == pd.Timestamp("2023-12-31")
    assert pd.Timestamp("2026-01-01") not in found.index


def test_controversies_count_cases_in_the_three_years_before_the_month():
    events = pd.DataFrame({"company_id": ["a"] * 2 + ["b"] * 5,
                           "date": pd.to_datetime(["2021-06-01", "2024-06-01"]
                                                  + ["2023-01-01"] * 5)})
    scores = controversy_scores(events, ["a", "b", "c"], [pd.Timestamp("2024-06-01")])
    assert scores["controversies_score"].tolist() == [75, 0, 100]


def test_total_needs_three_subscores_and_rank_needs_three_peers():
    companies = pd.DataFrame({"company_id": ["a", "b", "c", "d", "e"],
                              "nace_code": ["C20.1", "C20.1", "C20.1", "J58.2", "J58.2"]})
    inputs = pd.DataFrame({
        "company_id": ["a", "b", "c", "d", "e"],
        "fy_end": pd.to_datetime(["2023-12-31"] * 5),
        "published": pd.to_datetime(["2024-03-01"] * 5),
        "emissions_score": [10.0, 20.0, 30.0, 50.0, None],
        "targets_score": [10.0, 20.0, 30.0, 50.0, None],
        "green_revenue_score": [10.0, 20.0, 30.0, 50.0, 50.0],
    })
    no_events = pd.DataFrame({"company_id": [], "date": pd.to_datetime([])})
    scores = monthly_scores(inputs, no_events, companies, [pd.Timestamp("2024-06-01")])
    scores = scores.set_index("company_id")
    assert scores["total"].tolist()[:4] == pytest.approx([32.5, 40, 47.5, 62.5])
    assert pd.isna(scores.loc["e", "total"])
    assert scores["sector_rank"].tolist()[:3] == pytest.approx([100 / 3, 200 / 3, 100])
    assert pd.isna(scores.loc["d", "sector_rank"])
    assert scores["rating"].tolist()[:4] == ["D", "C", "C", "B"]
    assert pd.isna(scores.loc["e", "rating"])


def test_dating_check_compares_ratings_with_the_real_filing_date():
    tables = collected()
    tables["reports"]["document"] = "AR 2024 (NSM NI-000000001)"
    tables["reports"]["published"] = pd.to_datetime(["2025-06-30"])
    nsm = pd.DataFrame({"company_id": ["a"], "published": pd.to_datetime(["2025-03-01"]),
                        "nsm_ref": ["NI-000000001"]})
    no_events = pd.DataFrame({"company_id": [], "date": pd.to_datetime([])})
    months = pd.date_range("2025-04-01", "2025-08-01", freq="MS")
    share, company_months, moved = dating_check(tables["reports"], nsm, tables["segments"],
                                                tables["fx"], no_events,
                                                tables["companies"], months)
    assert (share, company_months, moved) == (pytest.approx(3 / 5), 5, 1)
