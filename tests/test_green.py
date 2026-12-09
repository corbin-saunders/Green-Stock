import pandas as pd
import pytest

from green_stock.green import check_collected, fx_year, sector_group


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
