
import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

APP_ID = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")

if not APP_ID or not APP_KEY:
    raise ValueError("API credentials are missing")

# API endpoint
url = "https://api.adzuna.com/v1/api/jobs/in/search/1"

params = {
    "app_id": APP_ID,
    "app_key": APP_KEY,
    "results_per_page": 20,
    "what": "data engineer",
    "where": "Bangalore",
    "content-type": "application/json"
}

# Send API request
try:
    response = requests.get(url, params=params, timeout=30)

except requests.RequestException:
    raise SystemExit("API connection failed")

print("HTTP Status:", response.status_code)

if response.status_code != 200:
    raise SystemExit("API request unsuccessful")

data = response.json()

jobs = data.get("results", [])

print("Total available jobs:", data.get("count", 0))
print("Jobs fetched:", len(jobs))

# Save the raw response
output_path = ROOT / "data" / "sample_jobs.json"
output_path.parent.mkdir(exist_ok=True)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(data, file, indent=4, ensure_ascii=False)

print("Data saved successfully")

# Display the first five jobs
for job in jobs[:5]:

    print("-" * 50)
    print("Title:", job.get("title"))
    print("Company:", job.get("company", {}).get("display_name"))
    print("Location:", job.get("location", {}).get("display_name"))
    print("Posted:", job.get("created"))
