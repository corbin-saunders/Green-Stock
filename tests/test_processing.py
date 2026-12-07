import pandas as pd

from green_stock.processing import check_processed, normalise_ticker


def test_normalise_ticker():
    assert normalise_ticker("bt-a.l") == "BT.A"
    assert normalise_ticker(" vod. ") == "VOD"
    assert normalise_ticker(None) is None


def company_tables(second_ticker):
    companies = pd.DataFrame({"company_id": ["a", "b"], "name": ["A plc", "B plc"]})
    tickers = pd.DataFrame({"company_id": ["a", "b"], "ticker": ["AAA", second_ticker],
                            "valid_from": pd.to_datetime([None, None]),
                            "valid_to": pd.to_datetime([None, None])})
    membership = pd.DataFrame({"company_id": ["a", "b"],
                               "start_date": pd.to_datetime(["2020-01-01", "2020-01-01"]),
                               "end_date": pd.to_datetime([None, None])})
    return companies, tickers, membership


def test_check_processed_passes_clean_tables():
    assert check_processed(*company_tables("BBB")) == []


def test_check_processed_catches_shared_ticker():
    problems = check_processed(*company_tables("AAA"))
    assert "two companies hold the same ticker at the same time" in problems
