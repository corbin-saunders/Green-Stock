import numpy as np
import pandas as pd

from green_stock.volatility import FORECASTS_DIR

from scipy import stats
from scipy.special import xlogy


LEVELS = {"var95": 0.05, "var975": 0.025, "var99": 0.01}


def load_forecast(name):
    return pd.read_parquet(FORECASTS_DIR / f"{name}.parquet")[["company_id", "date", "forecast"]]


def standardised_returns(returns, forecasts):
    out = returns[["company_id", "date", "log_return"]].merge(forecasts, on=["company_id", "date"])
    out["sigma"] = np.sqrt(out["forecast"])
    out["z"] = out["log_return"] / out["sigma"]
    return out


def tail_multipliers(z, method):
    if method == "normal":
        x = stats.norm.ppf(0.025)
        return {"var95": stats.norm.ppf(0.05), "var975": x, "var99": stats.norm.ppf(0.01),
                "es975": -stats.norm.pdf(x) / 0.025}
    if method == "student_t":
        nu, _, scale = stats.t.fit(z, floc=0)
        x = stats.t.ppf(0.025, nu)
        return {"var95": stats.t.ppf(0.05, nu) * scale, "var975": x * scale, "var99": stats.t.ppf(0.01, nu) * scale,
                "es975": -scale * (nu + x**2) / (nu - 1) * stats.t.pdf(x, nu) / 0.025, "nu": nu}
    if method == "fhs":
        cut = np.quantile(z, 0.025)
        return {"var95": np.quantile(z, 0.05), "var975": cut, "var99": np.quantile(z, 0.01),
                "es975": z[z <= cut].mean()}
    raise ValueError(f"Unknown method: {method}")


def monthly_multipliers(z_frame, methods=("normal", "student_t", "fhs"), start="2020-01-01"):
    rows = []
    for month in pd.date_range(start, z_frame["date"].max(), freq="MS"):
        past = z_frame.loc[z_frame["date"] < month, "z"].dropna().to_numpy()
        for method in methods:
            rows.append({"month": month, "method": method, **tail_multipliers(past, method)})
    return pd.DataFrame(rows)


def var_es(z_frame, multipliers):
    month = z_frame["date"].dt.to_period("M").dt.to_timestamp()
    out = z_frame.assign(month=month).merge(multipliers, on="month")
    for column in list(LEVELS) + ["es975"]:
        out[column] = out["sigma"] * out[column]
    for column in LEVELS:
        out["breach_" + column[3:]] = out["log_return"] < out[column]
    return out


def kupiec_pvalue(breaches, p):
    n, x = len(breaches), int(np.sum(breaches))
    rate = x / n
    lr = -2 * (xlogy(n - x, 1 - p) + xlogy(x, p) - xlogy(n - x, 1 - rate) - xlogy(x, rate))
    return stats.chi2.sf(lr, 1)


def christoffersen_pvalue(breaches):
    b = np.asarray(breaches, dtype=int)
    prev, curr = b[:-1], b[1:]
    n00, n01 = np.sum((prev == 0) & (curr == 0)), np.sum((prev == 0) & (curr == 1))
    n10, n11 = np.sum((prev == 1) & (curr == 0)), np.sum((prev == 1) & (curr == 1))
    p01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    p11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    p = (n01 + n11) / len(curr)
    lr = -2 * (xlogy(n00 + n10, 1 - p) + xlogy(n01 + n11, p)
               - xlogy(n00, 1 - p01) - xlogy(n01, p01) - xlogy(n10, 1 - p11) - xlogy(n11, p11))
    return stats.chi2.sf(lr, 1)


def company_backtests(risk, min_days=250):
    rows = []
    for (method, company_id), group in risk.groupby(["method", "company_id"]):
        if len(group) < min_days:
            continue
        group = group.sort_values("date")
        row = {"method": method, "company_id": company_id, "days": len(group)}
        for level, p in LEVELS.items():
            breaches = group["breach_" + level[3:]]
            row["kupiec_" + level[3:]] = kupiec_pvalue(breaches, p)
            row["christ_" + level[3:]] = christoffersen_pvalue(breaches)
        rows.append(row)
    return pd.DataFrame(rows)
