import numpy as np
import pandas as pd

from green_stock.prices import fix_unit_jumps


def test_fix_unit_jumps_rescales_earlier_prices():
    stocks = pd.DataFrame({"company_id": "a", "date": pd.date_range("2024-01-01", periods=3),
                           "close": [100.0, 101.0, 1.02]})
    for column in ["open", "high", "low"]:
        stocks[column] = stocks["close"]
    fixed = fix_unit_jumps(stocks)
    assert np.allclose(fixed["close"], [1.00, 1.01, 1.02])
