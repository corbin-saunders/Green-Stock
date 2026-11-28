import io
import re
import time

import pandas as pd
import requests

from green_stock.config import USER_AGENT

API_URL = "https://en.wikipedia.org/w/api.php"
REST_URL = "https://en.wikipedia.org/api/rest_v1/page/html"

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


def polite_get(url, params=None, max_retries=4):
    for attempt in range(max_retries):
        response = session.get(url, params=params, timeout=60)
        if response.status_code == 429:
            wait = int(response.headers.get("Retry-After", 20)) + 5
            print(f"Rate limited, waiting {wait}s (attempt {attempt + 1})")
            time.sleep(wait)
            continue
        response.raise_for_status()
        return response
    raise RuntimeError(f"Still rate limited after {max_retries} attempts: {url}")


def revision_before(title, date):
    params = {
        "action": "query",
        "prop": "revisions",
        "titles": title,
        "rvlimit": 1,
        "rvstart": f"{date}T00:00:00Z",
        "rvdir": "older",
        "rvprop": "ids|timestamp",
        "format": "json",
    }
    page = next(iter(polite_get(API_URL, params).json()["query"]["pages"].values()))
    revision = page["revisions"][0]
    return revision["revid"], revision["timestamp"]


def constituents_table(title, revision_id):
    url = f"{REST_URL}/{title.replace(' ', '_')}/{revision_id}"
    tables = pd.read_html(io.StringIO(polite_get(url).text))
    for table in tables:
        if any("ticker" in str(col).lower() for col in table.columns):
            return table
    raise ValueError(f"No table with a Ticker column found in revision {revision_id}")


def tidy_constituents(table):
    columns = {str(col).lower(): col for col in table.columns}

    company_col = next((original for lower, original in columns.items() if "company" in lower), None)
    ticker_col = next((original for lower, original in columns.items() if "ticker" in lower or "epic" in lower), None)

    if company_col is None or ticker_col is None:
        raise ValueError(f"Could not find company/ticker columns in: {list(table.columns)}")

    tidy = table[[company_col, ticker_col]].copy()
    tidy.columns = ["company", "ticker"]

    for col in ["company", "ticker"]:
        tidy[col] = (
            tidy[col]
            .astype(str)
            .str.replace(r"\[.*?\]", "", regex=True)
            .str.strip()
        )

    tidy = tidy[(tidy["ticker"] != "") & (tidy["ticker"].str.lower() != "nan")]
    return tidy.reset_index(drop=True)