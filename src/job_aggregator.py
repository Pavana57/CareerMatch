import os
import re
from urllib.parse import quote_plus
import requests

TIMEOUT = 20
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "CareerMatchPersonalJobSearch/1.0"})

def _strip_html(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", value).strip()

def _clean(title, company, location, description, url, source, posted_at="", work_mode=""):
    return {
        "title": title or "Untitled role",
        "company": company or "Not specified",
        "location": location or "",
        "description": _strip_html(description),
        "url": url or "",
        "source": source,
        "posted_at": posted_at or "",
        "work_mode": work_mode or "",
    }

def fetch_adzuna(query, location, limit):
    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        return [], "Not connected: add ADZUNA_APP_ID and ADZUNA_APP_KEY to .env"
    country = os.getenv("ADZUNA_COUNTRY", "in").lower()
    params = {"app_id": app_id, "app_key": app_key, "what": query, "where": location,
              "results_per_page": min(limit, 50), "content-type": "application/json"}
    response = SESSION.get(f"https://api.adzuna.com/v1/api/jobs/{country}/search/1", params=params, timeout=TIMEOUT)
    response.raise_for_status()
    jobs = []
    for item in response.json().get("results", []):
        jobs.append(_clean(item.get("title"), item.get("company", {}).get("display_name"),
            item.get("location", {}).get("display_name"), item.get("description"),
            item.get("redirect_url"), "Adzuna", item.get("created")))
    return jobs, f"Connected: {len(jobs)} listings returned"

def fetch_jooble(query, location, limit):
    key = os.getenv("JOOBLE_API_KEY")
    if not key:
        return [], "Not connected: add JOOBLE_API_KEY to .env"
    domain = os.getenv("JOOBLE_API_DOMAIN", "jooble.org").strip()
    endpoint = f"https://{domain}/api/{key}"
    response = SESSION.post(endpoint, json={"keywords": query, "location": location, "page": 1,
        "ResultOnPage": min(limit, 20)}, timeout=TIMEOUT)
    response.raise_for_status()
    jobs = []
    for item in response.json().get("jobs", []):
        jobs.append(_clean(item.get("title"), item.get("company"), item.get("location"),
            item.get("snippet"), item.get("link"), "Jooble", item.get("updated")))
    return jobs, f"Connected: {len(jobs)} listings returned"

def fetch_all_jobs(query, location, work_mode="Any", limit=20):
    providers = [
        ("Adzuna", lambda: fetch_adzuna(query, location, limit)),
        ("Jooble", lambda: fetch_jooble(query, location, limit)),
    ]
    all_jobs, status = [], {}
    for name, fetcher in providers:
        try:
            jobs, message = fetcher()
            all_jobs.extend(jobs)
            status[name] = message
        except requests.HTTPError as exc:
            status[name] = f"Provider returned HTTP error: {exc.response.status_code if exc.response else 'unknown'}"
        except requests.RequestException as exc:
            status[name] = f"Network/API error: {exc}"
        except (ValueError, KeyError, TypeError) as exc:
            status[name] = f"Could not read provider response: {exc}"

    unique, seen = [], set()
    for job in all_jobs:
        key = job["url"].split("?")[0].rstrip("/") if job["url"] else "|".join(
            [job["title"].lower(), job["company"].lower(), job["location"].lower()])
        if key and key not in seen:
            seen.add(key)
            unique.append(job)

    if location and location.strip().lower() not in ("any", "anywhere"):
        wanted = location.strip().lower()
        filtered = []
        for job in unique:
            loc = job.get("location", "").lower()
            if not loc or wanted in loc or loc in wanted:
                filtered.append(job)
        if filtered:
            unique = filtered

    if work_mode == "Remote":
        remote = [j for j in unique if "remote" in (j.get("location", "") + " " + j.get("description", "")).lower()]
        if remote:
            unique = remote
    elif work_mode in ("On-site", "Hybrid"):
        # Do not guess work mode when the provider does not specify it.
        known_remote = [j for j in unique if "remote" in (j.get("location", "") + " " + j.get("description", "")).lower()]
        if known_remote:
            unique = [j for j in unique if j not in known_remote]

    return unique, status

def build_manual_search_links(query, location):
    q = quote_plus(" ".join(x for x in [query, location] if x))
    return [
        {"name": "Search LinkedIn Jobs", "url": f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(query)}&location={quote_plus(location)}"},
        {"name": "Search Naukri", "url": f"https://www.naukri.com/{quote_plus(query.lower().replace(' ', '-'))}-jobs-in-{quote_plus(location.lower().replace(' ', '-'))}"},
        {"name": "Search Indeed", "url": f"https://in.indeed.com/jobs?q={quote_plus(query)}&l={quote_plus(location)}"},
    ]
