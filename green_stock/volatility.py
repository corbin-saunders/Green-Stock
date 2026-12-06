import numpy as np
import pandas as pd

from arch import arch_model
from joblib import Parallel, delayed

from green_stock.config import PROJECT_ROOT

LAMBDA = 0.94

PLAUSIBLE_RATIO = 10

FORECASTS_DIR = PROJECT_ROOT / "data" / "interim" / "forecasts"


def evaluation_sample(returns, members, start="2019-01-01", min_history=250):
    ordered = returns.sort_values(["company_id", "date"])
    history = ordered.groupby("company_id").cumcount()
    keep = ordered[(history >= min_history) & (ordered["date"] >= start)]
    return keep.merge(members, on=["company_id", "date"])


def qlike(forecast, actual):
    return np.log(forecast) + actual / forecast


def ewma_variance(returns, lam=LAMBDA, key="company_id"):
    ordered = returns.sort_values([key, "date"])
    squared = ordered["log_return"] ** 2
    smoothed = squared.groupby(ordered[key]).transform(
        lambda s: s.ewm(alpha=1 - lam, adjust=False).mean()
    )
    forecast = smoothed.groupby(ordered[key]).shift()
    return ordered[[key, "date"]].assign(forecast=forecast)


def apply_ewma_fallback(forecasts, ewma, ratio=PLAUSIBLE_RATIO):
    out = forecasts.merge(ewma.rename(columns={"forecast": "ewma"}),
                          on=["company_id", "date"], how="left")
    relative = out["forecast"] / out["ewma"]
    replace = out["forecast"].isna() | (relative > ratio) | (relative < 1 / ratio)
    out["fallback"] = out.get("fallback", False) | replace
    out["forecast"] = out["forecast"].where(~replace, out["ewma"])
    return out.drop(columns="ewma")


def garch_company(company_id, group, o, start, min_history):
    rows = []
    series = group.sort_values("date").set_index("date")["log_return"] * 100
    model = arch_model(series, mean="Constant", vol="GARCH", p=1, o=o, q=1, dist="t") #type: ignore
    refits = list(pd.date_range(start, series.index.max(), freq="MS"))
    ends = refits[1:] + [series.index.max() + pd.Timedelta(days=1)]

    for refit, end in zip(refits, ends):
        history = series[series.index < refit]
        if len(history) < min_history:
            continue
        result = model.fit(last_obs=len(history), disp="off")
        params = result.params
        persistence = params["alpha[1]"] + params["beta[1]"] + params.get("gamma[1]", 0) / 2
        bad_fit = result.convergence_flag != 0 or persistence >= 1
        made = result.forecast(start=history.index[-1], horizon=1, reindex=False).variance["h.1"]

        position = series.index.get_indexer(made.index) + 1
        valid = position < len(series)
        target = pd.Series(made.to_numpy()[valid], index=series.index[position[valid]])
        target = target[(target.index >= refit) & (target.index < end)]
        rows.append(pd.DataFrame({"company_id": company_id, "date": target.index,
                                  "forecast": np.nan if bad_fit else target.to_numpy() / 10_000}))
    if not rows:
        return pd.DataFrame(columns=["company_id", "date", "forecast"])
    return pd.concat(rows, ignore_index=True)


def garch_variance(returns, o=0, start="2019-01-01", min_history=250, n_jobs=-1):
    frames = Parallel(n_jobs=n_jobs)(
        delayed(garch_company)(company_id, group, o, start, min_history)
        for company_id, group in returns.groupby("company_id")
    )
    forecasts = pd.concat([f for f in frames if len(f)], ignore_index=True)
    return apply_ewma_fallback(forecasts, ewma_variance(returns))
