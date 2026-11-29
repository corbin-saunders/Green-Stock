import re

import pandas as pd

from green_stock.db import get_engine
from green_stock.config import PROJECT_ROOT

TICKER_CHANGES_PATH = PROJECT_ROOT / "references" / "ticker_changes.csv"


def normalise_ticker(ticker):
    if pd.isna(ticker):
        return None
    ticker = str(ticker).strip().upper()
    if ticker.endswith(".L"):
        ticker = ticker[:-2]
    ticker = ticker.rstrip(".")
    return ticker.replace("-", ".")


def name_key(name):
    key = str(name).lower()
    key = key.replace("&", " & ")
    key = key.replace(".", "")
    key = re.sub(r"\s+", " ", key).strip()
    key = re.sub(r" plc$", "", key)
    return key


def load_raw_snapshots():
    return pd.read_sql("SELECT * FROM index_snapshots_raw", get_engine())


def add_normalised_columns(raw):
    has_company = raw["company"].notna() & (raw["company"].astype("string").str.strip() != "")
    snapshots = raw[has_company].copy()
    snapshots["ticker_norm"] = snapshots["ticker"].map(normalise_ticker)
    snapshots["name_key"] = snapshots["company"].map(name_key)
    return snapshots


def load_ticker_changes(path=TICKER_CHANGES_PATH):
    changes = pd.read_csv(
        path, parse_dates=["effective_date", "old_name_until", "new_name_from"]
    )
    changes["company_id"] = changes["company_id"].fillna(changes["new_company"].map(name_key))
    return changes


def protected_companies(path=TICKER_CHANGES_PATH):
    return set(load_ticker_changes(path)["company_id"])


def check_ticker_chains(changes):
    ordered = changes.sort_values(["company_id", "effective_date"])
    previous_new = ordered.groupby("company_id")["new_ticker"].shift()
    broken = previous_new.notna() & (previous_new != ordered["old_ticker"])
    return ordered[broken]


def match_companies(snapshots, changes):
    result = snapshots.copy()
    result["company_key"] = result["name_key"]
    dates = pd.to_datetime(result["snapshot_date"])

    for change in changes.itertuples():
        old_match = result["name_key"] == name_key(change.old_company)
        if pd.notna(change.old_name_until):
            old_match &= dates < change.old_name_until

        new_match = result["name_key"] == name_key(change.new_company)
        if pd.notna(change.new_name_from):
            new_match &= dates >= change.new_name_from

        result.loc[old_match | new_match, "company_key"] = change.company_id

    return result


def ticker_timeline(changes):
    ordered = changes.sort_values(["company_id", "effective_date"])
    first = ordered.groupby("company_id").head(1)

    starts = pd.DataFrame({
        "company_id": first["company_id"],
        "from_date": pd.Timestamp.min,
        "ticker": first["old_ticker"],
    })
    steps = pd.DataFrame({
        "company_id": ordered["company_id"],
        "from_date": ordered["effective_date"],
        "ticker": ordered["new_ticker"],
    })

    timeline = pd.concat([starts, steps])
    timeline["ticker"] = timeline["ticker"].map(normalise_ticker)
    return timeline.sort_values(["company_id", "from_date"])


def apply_ticker_timeline(snapshots, changes):
    result = snapshots.copy()
    result["ticker_clean"] = result["ticker_norm"]
    dates = pd.to_datetime(result["snapshot_date"])

    for company_id, steps in ticker_timeline(changes).groupby("company_id"):
        is_company = result["company_key"] == company_id
        for step in steps.itertuples():
            result.loc[is_company & (dates >= step.from_date), "ticker_clean"] = step.ticker

    return result


def apply_ticker_changes(snapshots, path=TICKER_CHANGES_PATH):
    changes = load_ticker_changes(path)
    companies = match_companies(snapshots, changes)
    return apply_ticker_timeline(companies, changes)


def apply_latest_ticker(snapshots, protected):
    result = snapshots.copy()
    result["ticker_flag"] = ""
    dates = pd.to_datetime(result["snapshot_date"])

    latest_date = dates.groupby(result["company_key"]).transform("max")
    on_latest = dates == latest_date
    latest = result[on_latest].groupby("company_key")["ticker_clean"]

    result["latest_ticker"] = result["company_key"].map(latest.first())
    ambiguous = result["company_key"].map(latest.nunique()) > 1

    unprotected = ~result["company_key"].isin(protected)
    differs = result["ticker_clean"] != result["latest_ticker"]
    fix = unprotected & differs & ~ambiguous
    review = unprotected & ambiguous

    result.loc[fix, "ticker_clean"] = result.loc[fix, "latest_ticker"]
    result.loc[fix, "ticker_flag"] = "latest_applied"
    result.loc[review, "ticker_flag"] = "needs_review"
    return result.drop(columns="latest_ticker")