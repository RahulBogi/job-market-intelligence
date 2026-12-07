
import os
import json
import time
import requests

from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

# Project configuration
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

APP_ID = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")

if not APP_ID or not APP_KEY:
    raise ValueError("API credentials are missing")

BASE_URL = "https://api.adzuna.com/v1/api/jobs/in/search"

CITIES = [
    "Bangalore",
    "Hyderabad",
    "Pune",
    "Chennai",
    "Mumbai"
]

ROLES = [
    "data engineer",
    "data analyst",
    "data scientist",
    "software engineer"
]

PAGES = 2
RESULTS_PER_PAGE = 20


def fetch_jobs(role, city, page):

    url = f"{BASE_URL}/{page}"

    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "what": role,
        "where": city,
        "results_per_page": RESULTS_PER_PAGE,
        "sort_by": "date",
        "content-type": "application/json"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        if response.status_code in (401, 403, 429):
            raise SystemExit(
                f"Collection stopped: HTTP {response.status_code}"
            )

        if response.status_code != 200:
            print(f"Request failed: HTTP {response.status_code}")
            return []

        data = response.json()

        return data.get("results", [])

    except (requests.RequestException, ValueError):
        print(f"Request failed for {role} - {city}")
        return []


def collect_jobs():

    all_jobs = []

    for city in CITIES:

        for role in ROLES:

            for page in range(1, PAGES + 1):

                jobs = fetch_jobs(role, city, page)

                print(
                    f"{city} | {role} | "
                    f"Page {page} | {len(jobs)} jobs"
                )

                if not jobs:
                    break

                for job in jobs:

                    job["search_role"] = role
                    job["search_city"] = city
                    job["collected_at"] = datetime.now(
                        timezone.utc
                    ).isoformat()

                    all_jobs.append(job)

                time.sleep(1)

    return all_jobs


def save_jobs(jobs):

    output_dir = ROOT / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    )

    output_file = output_dir / f"jobs_{timestamp}.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(jobs, file, indent=4, ensure_ascii=False)

    print(f"\nData saved to: {output_file.name}")


if __name__ == "__main__":

    start = time.perf_counter()

    jobs = collect_jobs()

    save_jobs(jobs)

    unique_ids = {
        job["id"]
        for job in jobs
        if job.get("id")
    }

    print("\nCOLLECTION SUMMARY")
    print("Total records:", len(jobs))
    print("Unique job IDs:", len(unique_ids))
    print(
        "Execution time:",
        round(time.perf_counter() - start, 2),
        "seconds"
    )
