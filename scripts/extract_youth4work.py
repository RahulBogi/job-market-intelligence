import requests
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

url = (
    "https://mcp.youth4work.com"
    "/api/v1/public/tools/search_jobs"
)

payload = {
    "query": "data engineer",
    "city": "Bangalore"
}

try:
    response = requests.post(
        url,
        json=payload,
        timeout=30
    )

    print("HTTP Status:", response.status_code)

    if response.status_code != 200:
        print(response.text[:500])
        raise SystemExit("API request failed")

    data = response.json()

except requests.RequestException:
    raise SystemExit("API connection failed")

output_path = ROOT / "data" / "sample_youth4work.json"

output_path.parent.mkdir(exist_ok=True)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(data, file, indent=4, ensure_ascii=False)

print(json.dumps(data, indent=4)[:4000])

print("\nData saved successfully")