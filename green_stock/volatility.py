import numpy as np
import pandas as pd

LAMBDA = 0.94


def ewma_variance(returns, lam=LAMBDA, key="company_id"):
    ordered = returns.sort_values([key, "date"])
    squared = ordered["log_return"] ** 2
    smoothed = squared.groupby(ordered[key]).transform(
        lambda s: s.ewm(alpha=1 - lam, adjust=False).mean()
    )
    forecast = smoothed.groupby(ordered[key]).shift()
    return ordered[[key, "date"]].assign(forecast=forecast)


def evaluation_sample(returns, members, start="2019-01-01", min_history=250):
    ordered = returns.sort_values(["company_id", "date"])
    history = ordered.groupby("company_id").cumcount()
    keep = ordered[(history >= min_history) & (ordered["date"] >= start)]
    return keep.merge(members, on=["company_id", "date"])


def qlike(forecast, actual):
    return np.log(forecast) + actual / forecast
