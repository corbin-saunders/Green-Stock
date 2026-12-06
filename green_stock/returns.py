import numpy as np
import pandas as pd

from green_stock.config import PROJECT_ROOT

EXCLUDED_PATH = PROJECT_ROOT / "references" / "excluded_returns.csv"
MAX_GAP = 5


def load_excluded(path=EXCLUDED_PATH):
    return pd.read_csv(path, parse_dates=["date"])


def daily_returns(prices, calendar, key="company_id", excluded=None, max_gap=MAX_GAP):
    out = prices.sort_values([key, "date"]).copy()
    position = pd.Series(range(len(calendar)), index=calendar)
    out["gap"] = out["date"].map(position).groupby(out[key]).diff()
    out["log_return"] = np.log(out["close"] / out.groupby(key)["close"].shift())
    out = out.dropna(subset=["log_return"])

    if excluded is not None:
        keys = pd.MultiIndex.from_frame(out[[key, "date"]])
        wanted = pd.MultiIndex.from_frame(excluded[[key, "date"]])
        missing = wanted.difference(keys)
        if len(missing):
            raise ValueError(f"Excluded returns not found: {list(missing)}")
        out = out[~keys.isin(wanted)]

    out = out[out["gap"] <= max_gap].copy()
    out["simple_return"] = np.expm1(out["log_return"])
    return out[[key, "date", "gap", "log_return", "simple_return"]]
