
import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env", override=True)

API_KEY = os.getenv("JOOBLE_API_KEY", "").strip()

if not API_KEY:
    raise ValueError("Jooble API key is missing")

url = f"https://in.jooble.org/api/{API_KEY}"

# Define payload before sending the request
payload = {
    "keywords": "data engineer",
    "location": "Bangalore"
}

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json"
}

try:
    response = requests.post(
        url,
        json=payload,
        headers=headers,
        timeout=30
    )

except requests.RequestException:
    raise SystemExit("API connection failed")

print("HTTP Status:", response.status_code)

if response.status_code != 200:
    print("Server response:")
    print(response.text[:500].replace(API_KEY, "[REDACTED]"))
    raise SystemExit("API request unsuccessful")

data = response.json()

jobs = data.get("jobs", [])

print("Total available jobs:", data.get("totalCount", 0))
print("Jobs fetched:", len(jobs))

output_path = ROOT / "data" / "sample_jooble_jobs.json"

output_path.parent.mkdir(exist_ok=True)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(data, file, indent=4, ensure_ascii=False)

print("Data saved successfully")

for job in jobs[:5]:
    print("-" * 50)
    print("Title:", job.get("title"))
    print("Company:", job.get("company"))
    print("Location:", job.get("location"))
    print("Updated:", job.get("updated"))
