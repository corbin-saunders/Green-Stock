import numpy as np
import pandas as pd
import lightgbm as lgb
import statsmodels.api as sm

from arch import arch_model
from arch.bootstrap import MCS
from joblib import Parallel, delayed

from green_stock.config import PROJECT_ROOT
from green_stock.features import FEATURES, garman_klass

LAMBDA = 0.94

PLAUSIBLE_RATIO = 10

FORECASTS_DIR = PROJECT_ROOT / "data" / "interim" / "forecasts"

HAR_COLUMNS = ["rv_d", "rv_w", "rv_m"]

TARGET_FLOOR = 1e-8
BASE_PARAMS = {"objective": "gamma", "learning_rate": 0.05, "subsample": 0.8,
               "subsample_freq": 1, "colsample_bytree": 0.8, "verbose": -1}

LIGHTGBM_SETTINGS = {"num_leaves": 15, "min_child_samples": 1000}
LIGHTGBM_ROUNDS = 34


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


def har_features(returns):
    out = returns.sort_values(["company_id", "date"]).copy()
    squared = out["log_return"] ** 2
    by_company = squared.groupby(out["company_id"])
    out["rv_d"] = squared
    out["rv_w"] = by_company.transform(lambda s: s.rolling(5).mean())
    out["rv_m"] = by_company.transform(lambda s: s.rolling(22).mean())
    out["target"] = by_company.shift(-1)
    out["next_date"] = out.groupby("company_id")["date"].shift(-1)
    return out.dropna(subset=HAR_COLUMNS + ["next_date"])


def har_company(group, start, min_history):
    rows = []
    refits = list(pd.date_range(start, group["next_date"].max(), freq="MS"))
    ends = refits[1:] + [group["next_date"].max() + pd.Timedelta(days=1)]

    for refit, end in zip(refits, ends):
        train = group[group["next_date"] < refit]
        if len(train) < min_history:
            continue
        X = np.column_stack([np.ones(len(train)), train[HAR_COLUMNS]])
        coef = np.linalg.lstsq(X, train["target"], rcond=None)[0]

        test = group[(group["next_date"] >= refit) & (group["next_date"] < end)]
        predicted = coef[0] + test[HAR_COLUMNS].to_numpy() @ coef[1:]
        rows.append(pd.DataFrame({"company_id": test["company_id"], "date": test["next_date"],
                                  "forecast": np.where(predicted > 0, predicted, np.nan)}))
    return rows


def har_variance(returns, start="2019-01-01", min_history=250):
    features = har_features(returns)
    rows = []
    for _, group in features.groupby("company_id"):
        rows += har_company(group, start, min_history)
    forecasts = pd.concat(rows, ignore_index=True)
    return apply_ewma_fallback(forecasts, ewma_variance(returns))


def lightgbm_data(rows, columns=FEATURES):
    return lgb.Dataset(rows[columns], rows["target"].clip(lower=TARGET_FLOOR))


def tune_lightgbm(features, grid, columns=FEATURES, train_end="2018-01-01", valid_end="2019-01-01"):
    known = features[features["target"].notna()]
    train = known[known["next_date"] < train_end]
    valid = known[(known["next_date"] >= train_end) & (known["next_date"] < valid_end)]

    results = []
    for settings in grid:
        model = lgb.train({**BASE_PARAMS, **settings}, lightgbm_data(train, columns), num_boost_round=2000,
                          valid_sets=[lightgbm_data(valid, columns)],
                          callbacks=[lgb.early_stopping(100, verbose=False)])
        predicted = model.predict(valid[columns], num_iteration=model.best_iteration)
        results.append({**settings, "rounds": model.best_iteration,
                        "qlike": qlike(predicted, valid["target"]).mean()})
    return pd.DataFrame(results).sort_values("qlike")


def lightgbm_variance(features, returns, columns=FEATURES, start_year=2019,
                      settings=LIGHTGBM_SETTINGS, rounds=LIGHTGBM_ROUNDS):
    known = features[features["target"].notna()]
    rows, importance = [], {}
    for year in range(start_year, features["next_date"].max().year + 1):
        refit, end = pd.Timestamp(year, 1, 1), pd.Timestamp(year + 1, 1, 1)
        model = lgb.train({**BASE_PARAMS, **settings},
                          lightgbm_data(known[known["next_date"] < refit], columns), num_boost_round=rounds)
        test = features[(features["next_date"] >= refit) & (features["next_date"] < end)]
        rows.append(pd.DataFrame({"company_id": test["company_id"], "date": test["next_date"],
                                  "forecast": model.predict(test[columns])}))
        importance[year] = model.feature_importance(importance_type="gain")

    forecasts = apply_ewma_fallback(pd.concat(rows, ignore_index=True), ewma_variance(returns))
    importance = pd.DataFrame(importance, index=columns)
    return forecasts, importance


LOSSES = {"qlike": qlike, "mse": lambda forecast, actual: (forecast - actual) ** 2}


def combine_forecasts(names, name):
    merged = None
    for model in names:
        frame = pd.read_parquet(FORECASTS_DIR / f"{model}.parquet")[["company_id", "date", "forecast"]]
        frame = frame.rename(columns={"forecast": model})
        merged = frame if merged is None else merged.merge(frame, on=["company_id", "date"])
    merged["forecast"] = merged[names].mean(axis=1)
    merged[["company_id", "date", "forecast"]].to_parquet(FORECASTS_DIR / f"{name}.parquet", index=False)
    return merged


def model_forecasts(returns, members, names, prices=None):
    scored = evaluation_sample(returns, members)
    for name in names:
        model = pd.read_parquet(FORECASTS_DIR / f"{name}.parquet")[["company_id", "date", "forecast"]]
        scored = scored.merge(model.rename(columns={"forecast": name}), on=["company_id", "date"])
    scored["squared"] = scored["log_return"] ** 2
    if prices is not None:
        ohlc = prices[["company_id", "date", "open", "high", "low", "close"]]
        scored = scored.merge(ohlc, on=["company_id", "date"], how="left")
        scored["gk"] = garman_klass(scored)
    return scored


def score_table(scored, names, actual="squared", loss="qlike"):
    rows = scored.dropna(subset=[actual])
    losses = pd.DataFrame({name: LOSSES[loss](rows[name], rows[actual]) for name in names})
    table = losses.groupby(rows["index_name"]).mean()
    table.loc["All"] = losses.mean()
    return table


def score_models(returns, members, names):
    scored = model_forecasts(returns, members, names)
    return len(scored), score_table(scored, names)


def row_losses(scored, names, actual="squared"):
    losses = pd.DataFrame({name: qlike(scored[name], scored[actual]) for name in names})
    return losses.assign(date=scored["date"], index_name=scored["index_name"])


def diebold_mariano(daily, model, benchmark):
    diff = (daily[model] - daily[benchmark]).dropna()
    lags = int(4 * (len(diff) / 100) ** (2 / 9))
    fit = sm.OLS(diff.to_numpy(), np.ones(len(diff))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return {"model": model, "benchmark": benchmark, "mean_diff": diff.mean(),
            "t_stat": fit.tvalues[0], "p_value": fit.pvalues[0]}


def confidence_set(daily, names, size=0.10, seed=42):
    mcs = MCS(daily[names], size=size, reps=1000, seed=seed)
    mcs.compute()
    return mcs.included, mcs.pvalues


def stressed_days(index_returns, dates, window=22, quantile=0.9):
    # Labels test days for reporting only. The cut-off uses the whole test period
    # (hindsight), so this must never be used as a forecast input.
    ftse = index_returns[index_returns["index_name"] == "FTSE 100"].set_index("date")["log_return"].sort_index()
    market_vol = (ftse ** 2).rolling(window).mean().shift()
    market_vol = market_vol[market_vol.index.isin(dates)]
    return market_vol >= market_vol.quantile(quantile)
