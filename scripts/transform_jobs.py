
import json
import re
import pandas as pd

from pathlib import Path
from skill_mapping import SKILL_ALIASES, SKILL_CATEGORIES

ROOT = Path(__file__).resolve().parents[1]


def normalize_skill(skill):

    skill = skill.strip()

    return SKILL_ALIASES.get(
        skill.lower(),
        skill.title()
    )


def categorize_skill(skill):

    for category, skills in SKILL_CATEGORIES.items():

        if skill.lower() in [s.lower() for s in skills]:
            return category

    return "Other"


def parse_experience(value):

    if pd.isna(value):
        return None, None

    numbers = re.findall(r"\d+", str(value))

    if len(numbers) == 2:
        minimum = int(numbers[0])
        maximum = int(numbers[1])

        if minimum <= maximum:
            return minimum, maximum

    if len(numbers) == 1:
        return int(numbers[0]), None

    return None, None


def normalize_title(title):

    title = title.strip()

    title = re.sub(
        r"\bSr\.?\s+",
        "Senior ",
        title,
        flags=re.IGNORECASE
    )

    title = re.sub(
        r"\bJr\.?\s+",
        "Junior ",
        title,
        flags=re.IGNORECASE
    )

    return title


def transform_jobs(jobs):

    clean_jobs = []
    job_skills = []

    seen_ids = set()

    for job in jobs:

        source_id = job.get("id")

        if source_id is None:
            continue

        job_id = f"youth4work_{source_id}"

        if job_id in seen_ids:
            continue

        seen_ids.add(job_id)

        minimum, maximum = parse_experience(
            job.get("experienceYears")
        )

        city = job.get("city", "").strip()

        if city.lower() == "bangalore":
            city = "Bengaluru"

        clean_jobs.append({
            "job_id": job_id,
            "source": "Youth4work",
            "original_title": job.get("title"),
            "title": normalize_title(
                job.get("title") or ""
            ),
            "company": job.get("company"),
            "city": city,
            "employment_type": job.get("type"),
            "experience_min": minimum,
            "experience_max": maximum,
            "posted_date": job.get("posted"),
            "url": job.get("url")
        })

        raw_skills = job.get("skills") or ""

        unique_skills = {
            normalize_skill(skill)
            for skill in raw_skills.split(",")
            if skill.strip()
        }

        for skill in sorted(unique_skills):

            job_skills.append({
                "job_id": job_id,
                "skill_name": skill,
                "category": categorize_skill(skill)
            })

    return clean_jobs, job_skills


if __name__ == "__main__":

    input_file = (
        ROOT / "data" / "sample_youth4work.json"
    )

    with open(input_file, encoding="utf-8") as file:
        data = json.load(file)

    jobs, skills = transform_jobs(
        data.get("results", [])
    )

    jobs_df = pd.DataFrame(jobs)
    skills_df = pd.DataFrame(skills)

    for column in ["experience_min", "experience_max"]:
        jobs_df[column] = jobs_df[column].astype("Int64")

    output_dir = ROOT / "data" / "processed"

    output_dir.mkdir(parents=True, exist_ok=True)

    jobs_df.to_csv(
        output_dir / "jobs.csv",
        index=False
    )

    skills_df.to_csv(
        output_dir / "job_skills.csv",
        index=False
    )

    print("\nTRANSFORMATION SUMMARY")

    print("Clean job records:", len(jobs_df))

    print("Job-skill relationships:", len(skills_df))

    print("Unique skills:", skills_df["skill_name"].nunique())

    print("\nTOP 10 NORMALIZED SKILLS")

    print(
        skills_df["skill_name"]
        .value_counts()
        .head(10)
    )

    print("\nSKILL CATEGORIES")

    print(skills_df["category"].value_counts())

    print("\nTRANSFORMED JOBS")

    print(
        jobs_df[[
            "title",
            "experience_min",
            "experience_max"
        ]].to_string(index=False)
    )

    print("\nTransformation completed successfully")
