import numpy as np
import pandas as pd

from green_stock.returns import daily_returns

CALENDAR = pd.Series(pd.bdate_range("2024-01-01", periods=10))


def prices_on(days):
    return pd.DataFrame({"company_id": "a", "date": CALENDAR[days].to_numpy(),
                         "close": [100.0, 110.0, 99.0, 120.0][:len(days)]})


def test_daily_returns_values_and_long_gap():
    returns = daily_returns(prices_on([0, 1, 2, 9]), CALENDAR)
    assert list(returns["date"]) == list(CALENDAR[[1, 2]])
    assert np.isclose(returns["log_return"].iloc[0], np.log(110 / 100))


def test_daily_returns_drops_excluded_rows():
    excluded = pd.DataFrame({"company_id": ["a"], "date": [CALENDAR[2]]})
    returns = daily_returns(prices_on([0, 1, 2]), CALENDAR, excluded=excluded)
    assert list(returns["date"]) == [CALENDAR[1]]
