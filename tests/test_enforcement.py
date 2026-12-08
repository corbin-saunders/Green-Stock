import pandas as pd

from green_stock.enforcement import enforcement_events, prosecution_cases


def test_charges_on_one_day_are_one_case():
    charges = pd.DataFrame({
        "defendant": ["X WATER LTD", "X WATER LTD", "X Water Ltd", "OTHER LTD"],
        "date": pd.to_datetime(["2020-03-02", "2020-03-02", "2021-06-01", "2020-03-02"]),
        "fine": [1000.0, 2000.0, 500.0, 100.0],
    })
    defendants = pd.DataFrame({"defendant": ["X WATER LTD", "X Water Ltd"],
                               "company_id": ["x", "x"]})
    cases = prosecution_cases(charges, defendants)
    assert len(cases) == 2  # unmapped defendant dropped
    first = cases.iloc[0]
    assert first["charges"] == 2 and first["fine"] == 3000.0


def test_events_combine_cases_and_undertakings():
    cases = pd.DataFrame({"company_id": ["x"], "date": pd.to_datetime(["2021-06-01"]),
                          "type": ["conviction"]})
    undertakings = pd.DataFrame({"company_id": ["x"], "date": pd.to_datetime(["2020-01-10"]),
                                 "type": ["undertaking"]})
    events = enforcement_events(cases, undertakings)
    assert list(events["type"]) == ["undertaking", "conviction"]
