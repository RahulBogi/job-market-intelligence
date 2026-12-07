
import csv

from pathlib import Path
from db_connection import get_connection

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"


def load_jobs():

    conn = get_connection()
    cursor = conn.cursor()

    jobs_count = 0
    relationships_count = 0

    try:

        # Load job records
        with open(
            DATA_DIR / "jobs.csv",
            encoding="utf-8"
        ) as file:

            jobs = csv.DictReader(file)

            for job in jobs:

                cursor.execute("""
                    INSERT INTO jobs (
                        job_id,
                        source,
                        original_title,
                        title,
                        company,
                        city,
                        employment_type,
                        experience_min,
                        experience_max,
                        posted_date,
                        url
                    )
                    VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (job_id)
                    DO UPDATE SET
                        original_title = EXCLUDED.original_title,
                        title = EXCLUDED.title,
                        company = EXCLUDED.company,
                        city = EXCLUDED.city,
                        employment_type = EXCLUDED.employment_type,
                        experience_min = EXCLUDED.experience_min,
                        experience_max = EXCLUDED.experience_max,
                        posted_date = EXCLUDED.posted_date,
                        url = EXCLUDED.url,
                        loaded_at = CURRENT_TIMESTAMP
                """, (
                    job["job_id"],
                    job["source"],
                    job["original_title"],
                    job["title"],
                    job["company"],
                    job["city"],
                    job["employment_type"],
                    job["experience_min"] or None,
                    job["experience_max"] or None,
                    job["posted_date"] or None,
                    job["url"]
                ))

                # Remove old skill relationships
                cursor.execute("""
                    DELETE FROM job_skills
                    WHERE job_id = %s
                """, (job["job_id"],))

                jobs_count += 1

        # Load skills and relationships
        with open(
            DATA_DIR / "job_skills.csv",
            encoding="utf-8"
        ) as file:

            skills = csv.DictReader(file)

            for skill in skills:

                cursor.execute("""
                    INSERT INTO skills (
                        skill_name,
                        category
                    )
                    VALUES (%s, %s)
                    ON CONFLICT (skill_name)
                    DO UPDATE SET
                        category = EXCLUDED.category
                    RETURNING skill_id
                """, (
                    skill["skill_name"],
                    skill["category"]
                ))

                skill_id = cursor.fetchone()[0]

                cursor.execute("""
                    INSERT INTO job_skills (
                        job_id,
                        skill_id
                    )
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING
                """, (
                    skill["job_id"],
                    skill_id
                ))

                relationships_count += 1

        conn.commit()

        print("Data loading successful!")
        print("Jobs processed:", jobs_count)
        print("Relationships processed:", relationships_count)

    except Exception:

        conn.rollback()

        print("Loading failed. Transaction rolled back.")

        raise

    finally:

        cursor.close()
        conn.close()


if __name__ == "__main__":
    load_jobs()
