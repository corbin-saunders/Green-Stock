import re

import pandas as pd

from green_stock.db import get_engine
from green_stock.config import PROJECT_ROOT

TICKER_CHANGES_PATH = PROJECT_ROOT / "references" / "ticker_changes.csv"


def normalise_ticker(ticker):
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
    snapshots = raw.copy()
    snapshots["ticker_norm"] = snapshots["ticker"].map(normalise_ticker)
    snapshots["name_key"] = snapshots["company"].map(name_key)
    return snapshots


def apply_ticker_changes(snapshots, path=TICKER_CHANGES_PATH):
    changes = pd.read_csv(path, parse_dates=["effective_date"])
    result = snapshots.copy()
    result["company_key"] = result["name_key"]
    result["ticker_clean"] = result["ticker_norm"]
    snapshot_dates = pd.to_datetime(result["snapshot_date"])

    for change in changes.itertuples():
        names = {name_key(change.old_company), name_key(change.new_company)}
        is_company = result["name_key"].isin(names)
        before_change = snapshot_dates < change.effective_date

        result.loc[is_company, "company_key"] = name_key(change.new_company)
        result.loc[is_company & before_change, "ticker_clean"] = normalise_ticker(change.old_ticker)
        result.loc[is_company & ~before_change, "ticker_clean"] = normalise_ticker(change.new_ticker)

    return result