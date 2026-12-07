import numpy as np
import pandas as pd

from green_stock.volatility import ewma_variance


def test_ewma_forecast_uses_only_earlier_returns():
    rng = np.random.default_rng(0)
    returns = pd.DataFrame({"company_id": "a", "date": pd.bdate_range("2024-01-01", periods=50),
                            "log_return": rng.normal(0, 0.02, 50)})
    before = ewma_variance(returns)["forecast"].to_numpy()

    changed = returns.copy()
    changed.loc[30, "log_return"] = 0.5
    after = ewma_variance(changed)["forecast"].to_numpy()

    assert np.isnan(before[0])
    assert np.allclose(before[1:31], after[1:31])
    assert not np.isclose(before[31], after[31])
