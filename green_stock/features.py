import numpy as np
import pandas as pd

WINDOWS = {"d": 1, "w": 5, "m": 22, "y": 250}
FEATURES = [
    "rv_d", "rv_w", "rv_m", "gk_d", "gk_w", "gk_m", "overnight", "ret_1", "ret_5",
    "volume_ratio", "mkt100_d", "mkt100_w", "mkt100_m", "mkt250_d", "mkt250_w", "mkt250_m", "ftse100",
]

RANGE_LIMIT = 10

WICK_LIMIT = 2


def rolling_means(values, groups, prefix):
    by_group = values.groupby(groups)
    return {f"{prefix}_{name}": by_group.transform(lambda s: s.rolling(w).mean())
            for name, w in WINDOWS.items()}


def valid_against_close(prices, column):
    return (prices[column] / prices["close"]).between(1 / RANGE_LIMIT, RANGE_LIMIT)


def valid_range(prices):
    open_ok = prices["open"].where(valid_against_close(prices, "open"))
    body_low = pd.concat([open_ok, prices["close"]], axis=1).min(axis=1)
    body_high = pd.concat([open_ok, prices["close"]], axis=1).max(axis=1)
    return (valid_against_close(prices, "open")
            & (prices["low"] >= body_low / WICK_LIMIT) & (prices["high"] <= body_high * WICK_LIMIT))


def garman_klass(prices):
    high_low = np.log(prices["high"] / prices["low"])
    close_open = np.log(prices["close"] / prices["open"])
    gk = (0.5 * high_low**2 - (2 * np.log(2) - 1) * close_open**2).clip(lower=0)
    return gk.where(valid_range(prices))


def market_features(index_returns):
    frames = []
    for name, short in [("FTSE 100", "mkt100"), ("FTSE 250", "mkt250")]:
        index = index_returns[index_returns["index_name"] == name].sort_values("date")
        squared = index["log_return"] ** 2
        columns = {f"{short}_{k}": squared.rolling(w).mean().to_numpy() for k, w in WINDOWS.items()}
        frames.append(pd.DataFrame(columns, index=index["date"].to_numpy()))
    return pd.concat(frames, axis=1).rename_axis("date").reset_index()


def build_features(prices, returns, index_returns, members):
    p = prices.sort_values(["company_id", "date"]).copy()
    previous_close = p.groupby("company_id")["close"].shift()
    p["overnight"] = np.log(p["open"].where(valid_against_close(p, "open")) / previous_close) ** 2
    p["gk"] = garman_klass(p)
    p["volume_ratio"] = p["volume"] / p.groupby("company_id")["volume"].transform(
        lambda s: s.rolling(22).mean())

    flags = members.assign(ftse100=(members["index_name"] == "FTSE 100").astype(float))
    out = (returns[["company_id", "date", "log_return"]]
           .merge(p[["company_id", "date", "overnight", "gk", "volume_ratio"]], on=["company_id", "date"], how="left")
           .merge(flags[["company_id", "date", "ftse100"]], on=["company_id", "date"], how="left")
           .merge(market_features(index_returns), on="date", how="left")
           .sort_values(["company_id", "date"]).reset_index(drop=True))

    groups = out["company_id"]
    squared = out["log_return"] ** 2
    out = out.assign(**rolling_means(squared, groups, "rv"), **rolling_means(out["gk"], groups, "gk"))
    out["ret_1"] = out["log_return"]
    out["ret_5"] = out["log_return"].groupby(groups).transform(lambda s: s.rolling(5).sum())
    out["target"] = squared.groupby(groups).shift(-1)
    out["next_date"] = out.groupby("company_id")["date"].shift(-1)
    return out
