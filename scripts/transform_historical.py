
import json
import csv

from pathlib import Path
from datetime import datetime
from collections import Counter

from transform_jobs import (
    normalize_skill,
    categorize_skill,
    parse_experience,
    normalize_title
)

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "historical"
OUTPUT_DIR = ROOT / "data" / "processed"

JOB_COLUMNS = [
    "job_id",
    "source",
    "original_title",
    "title",
    "company",
    "city",
    "employment_type",
    "experience_min",
    "experience_max",
    "posted_date",
    "url"
]

SKILL_COLUMNS = [
    "job_id",
    "skill_name",
    "category"
]


def normalize_location(location):

    location = str(location or "").strip()

    location = location.replace(
        "Bangalore", "Bengaluru"
    )

    location = location.replace(
        "Gurgaon", "Gurugram"
    )

    return location or None


def parse_date(value):

    try:
        date = datetime.fromisoformat(
            str(value)
        ).date()

        if date.year < 2000:
            return None

        return date.isoformat()

    except (ValueError, TypeError):
        return None


def transform_historical():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    seen_ids = set()
    unique_skills = set()

    stats = Counter()

    jobs_path = OUTPUT_DIR / "historical_jobs.csv"
    skills_path = OUTPUT_DIR / "historical_job_skills.csv"

    with open(
        jobs_path, "w", newline="", encoding="utf-8"
    ) as jobs_file, open(
        skills_path, "w", newline="", encoding="utf-8"
    ) as skills_file:

        jobs_writer = csv.DictWriter(
            jobs_file,
            fieldnames=JOB_COLUMNS
        )

        skills_writer = csv.DictWriter(
            skills_file,
            fieldnames=SKILL_COLUMNS
        )

        jobs_writer.writeheader()
        skills_writer.writeheader()

        for file_path in sorted(
            DATA_DIR.glob("*.jsonl")
        ):

            print("Processing:", file_path.name)

            with open(
                file_path, encoding="utf-8"
            ) as file:

                for line in file:

                    stats["raw_records"] += 1

                    try:
                        job = json.loads(line)

                    except json.JSONDecodeError:
                        stats["invalid_json"] += 1
                        continue

                    source_id = job.get("jobId")

                    title = job.get("title")

                    if not source_id or not title:
                        stats["invalid_jobs"] += 1
                        continue

                    job_id = f"naukri_{source_id}"

                    if job_id in seen_ids:
                        stats["duplicate_jobs"] += 1
                        continue

                    seen_ids.add(job_id)

                    minimum, maximum = parse_experience(
                        job.get("experience")
                    )

                    posted_date = parse_date(
                        job.get("createdDate")
                    )

                    if minimum is None:
                        stats["unknown_experience"] += 1

                    if posted_date is None:
                        stats["invalid_dates"] += 1

                    jobs_writer.writerow({
                        "job_id": job_id,
                        "source": "Naukri",
                        "original_title": title,
                        "title": normalize_title(title),
                        "company": job.get("companyName"),
                        "city": normalize_location(
                            job.get("location")
                        ),
                        "employment_type": None,
                        "experience_min": minimum,
                        "experience_max": maximum,
                        "posted_date": posted_date,
                        "url": job.get("jdURL")
                    })

                    stats["clean_jobs"] += 1

                    raw_skills = job.get(
                        "tagsAndSkills"
                    ) or ""

                    skills = {
                        normalize_skill(skill)
                        for skill in raw_skills.split(",")
                        if skill.strip()
                    }

                    if not skills:
                        stats["jobs_without_skills"] += 1

                    for skill in sorted(skills):

                        skills_writer.writerow({
                            "job_id": job_id,
                            "skill_name": skill,
                            "category": categorize_skill(
                                skill
                            )
                        })

                        unique_skills.add(skill)

                        stats["relationships"] += 1

    print("\nTRANSFORMATION SUMMARY")

    for metric, value in stats.items():
        print(f"{metric}: {value:,}")

    print("Unique skills:", len(unique_skills))

    print("\nOutput files:")
    print(jobs_path.name)
    print(skills_path.name)


if __name__ == "__main__":
    transform_historical()
