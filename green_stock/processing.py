import re

import pandas as pd

from green_stock.db import get_engine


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