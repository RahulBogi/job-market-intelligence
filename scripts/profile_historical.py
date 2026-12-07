
import json

from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "historical"


def profile_file(file_path):

    total_records = 0
    invalid_records = 0

    field_counts = Counter()

    sample = None

    with open(file_path, encoding="utf-8") as file:

        for line in file:

            try:
                record = json.loads(line)

                if not isinstance(record, dict):
                    invalid_records += 1
                    continue

            except json.JSONDecodeError:
                invalid_records += 1
                continue

            total_records += 1

            field_counts.update(record.keys())

            if sample is None:
                sample = record

    print("\n" + "=" * 60)

    print("FILE:", file_path.name)

    print("Valid records:", total_records)
    print("Invalid records:", invalid_records)

    print("\nAVAILABLE FIELDS")

    for field, count in field_counts.items():

        print(
            f"{field}: {count} records"
        )

    print("\nSAMPLE RECORD")

    if sample:

        for key, value in sample.items():

            print(f"{key}: {str(value)[:500]}")


if __name__ == "__main__":

    for file_path in sorted(DATA_DIR.glob("*.jsonl")):

        profile_file(file_path)
