import io
import time

import pandas as pd
import requests

from green_stock.config import USER_AGENT
from green_stock.db import get_engine


API_URL = "https://en.wikipedia.org/w/api.php"
REST_URL = "https://en.wikipedia.org/api/rest_v1/page/html"

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT

TICKER_KEYWORDS = ("ticker", "epic")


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
        if any(keyword in str(col).lower() for col in table.columns for keyword in TICKER_KEYWORDS):
            return table
    raise ValueError(f"No table with a Ticker column found in revision {revision_id}")


def tidy_constituents(table):
    columns = {str(col).lower(): col for col in table.columns}

    company_col = next((original for lower, original in columns.items() if "company" in lower), None)
    ticker_col = next((original for lower, original in columns.items() if any(k in lower for k in TICKER_KEYWORDS)), None)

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


def month_starts(start, end=None):
    end = end or pd.Timestamp.today()
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(start, end, freq="MS")]


def take_snapshot(index_name, title, date, revision_id, revision_timestamp, table):
    snapshot = table.copy()
    snapshot.insert(0, "index_name", index_name)
    snapshot.insert(1, "snapshot_date", pd.to_datetime(date).date())
    snapshot.insert(2, "revision_id", revision_id)
    snapshot.insert(3, "revision_timestamp", pd.to_datetime(revision_timestamp))
    return snapshot


def collect_snapshots(index_name, title, start):
    snapshots, failures = [], []
    last_revision_id, last_table = None, None

    for date in month_starts(start):
        try:
            revision_id, revision_timestamp = revision_before(title, date)
            if revision_id != last_revision_id:
                time.sleep(2)
                last_table = tidy_constituents(constituents_table(title, revision_id))
                last_revision_id = revision_id
            snapshots.append(
                take_snapshot(index_name, title, date, revision_id, revision_timestamp, last_table)
            )
            print(f"{index_name} {date}: {len(last_table)} rows (revision {revision_id})")
        except Exception as error:
            failures.append({"index_name": index_name, "date": date, "error": str(error)})
            print(f"{index_name} {date}: FAILED ({error})")
        time.sleep(3)

    combined = pd.concat(snapshots, ignore_index=True) if snapshots else pd.DataFrame()
    return combined, failures


def main():
    start_time = time.perf_counter()

    ftse100, failures100 = collect_snapshots("FTSE 100", "FTSE 100 Index", "2015-01-01")
    print(f"FTSE 100 done in {(time.perf_counter() - start_time) / 60:.1f} minutes")

    ftse250, failures250 = collect_snapshots("FTSE 250", "FTSE 250 Index", "2018-01-01")

    snapshots = pd.concat([ftse100, ftse250], ignore_index=True)
    snapshots.to_sql("index_snapshots_raw", get_engine(), if_exists="replace", index=False)

    print(f"Saved {len(snapshots)} rows to index_snapshots_raw")
    failures = failures100 + failures250
    print(f"{len(failures)} failed dates")
    for failure in failures:
        print(failure)

    print(f"Total time: {(time.perf_counter() - start_time) / 60:.1f} minutes")

if __name__ == "__main__":
    main()