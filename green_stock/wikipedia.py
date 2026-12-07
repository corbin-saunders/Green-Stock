import time

import requests

from green_stock.config import USER_AGENT

API_URL = "https://en.wikipedia.org/w/api.php"
REST_URL = "https://en.wikipedia.org/api/rest_v1/page/html"

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


def polite_get(url, params=None, max_retries=4):
    for attempt in range(max_retries):
        try:
            response = session.get(url, params=params, timeout=60)
        except (requests.ConnectionError, requests.Timeout) as error:
            wait = 10 * (attempt + 1)
            print(f"Connection problem ({type(error).__name__}), waiting {wait}s (attempt {attempt + 1})")
            time.sleep(wait)
            continue

        if response.status_code == 429:
            wait = int(response.headers.get("Retry-After", 20)) + 5
            print(f"Rate limited, waiting {wait}s (attempt {attempt + 1})")
            time.sleep(wait)
            continue

        if response.status_code >= 500:
            wait = 10 * (attempt + 1)
            print(f"Server error {response.status_code}, waiting {wait}s (attempt {attempt + 1})")
            time.sleep(wait)
            continue

        response.raise_for_status()
        return response

    raise RuntimeError(f"Gave up after {max_retries} attempts: {url}")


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


def revision_html(title, revision_id):
    url = f"{REST_URL}/{title.replace(' ', '_')}/{revision_id}"
    return polite_get(url).text


def follow_redirects(title, redirects):
    seen = set()
    while title in redirects and title not in seen:
        seen.add(title)
        title = redirects[title]
    return title


def resolve_titles(names, batch_size=50, pause=1):
    names = list(dict.fromkeys(names))
    resolved = {}

    for start in range(0, len(names), batch_size):
        batch = names[start:start + batch_size]
        params = {
            "action": "query",
            "titles": "|".join(batch),
            "redirects": 1,
            "prop": "pageprops",
            "ppprop": "disambiguation",
            "format": "json",
            "formatversion": 2,
        }
        query = polite_get(API_URL, params).json()["query"]

        normalised = {item["from"]: item["to"] for item in query.get("normalized", [])}
        redirects = {item["from"]: item["to"] for item in query.get("redirects", [])}
        unusable = {
            page["title"]
            for page in query["pages"]
            if page.get("missing") or page.get("invalid")
            or "disambiguation" in page.get("pageprops", {})
        }

        for name in batch:
            title = follow_redirects(normalised.get(name, name), redirects)
            resolved[name] = None if title in unusable else title

        time.sleep(pause)

    return resolved
