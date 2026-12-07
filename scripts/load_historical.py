
import csv
import time

from pathlib import Path
from psycopg2.extras import execute_values
from db_connection import get_connection

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"

BATCH_SIZE = 1000


def read_batches(file_path):

    with open(file_path, encoding="utf-8") as file:

        reader = csv.DictReader(file)

        batch = []

        for row in reader:

            batch.append(row)

            if len(batch) == BATCH_SIZE:

                yield batch

                batch = []

        if batch:
            yield batch


def load_historical():

    start = time.perf_counter()

    conn = get_connection()
    cursor = conn.cursor()

    jobs_count = 0
    relationships_count = 0

    try:

        print("Loading historical jobs...")

        for batch in read_batches(
            DATA_DIR / "historical_jobs.csv"
        ):

            values = [
                (
                    job["job_id"],
                    job["source"],
                    job["original_title"],
                    job["title"],
                    job["company"],
                    job["city"],
                    job["employment_type"] or None,
                    job["experience_min"] or None,
                    job["experience_max"] or None,
                    job["posted_date"] or None,
                    job["url"]
                )
                for job in batch
            ]

            execute_values(cursor, """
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
                VALUES %s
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
            """, values, page_size=BATCH_SIZE)

            # Remove previous skill relationships
            job_ids = [job["job_id"] for job in batch]

            cursor.execute("""
                DELETE FROM job_skills
                WHERE job_id = ANY(%s)
            """, (job_ids,))

            jobs_count += len(batch)

            if jobs_count % 10000 == 0:
                print(f"Jobs processed: {jobs_count:,}")

        print(f"Total jobs processed: {jobs_count:,}")

        print("\nLoading unique skills...")

        unique_skills = {}

        for batch in read_batches(
            DATA_DIR / "historical_job_skills.csv"
        ):

            for row in batch:

                unique_skills[row["skill_name"]] = (
                    row["category"]
                )

        skill_values = list(unique_skills.items())

        if skill_values:

            execute_values(cursor, """
                INSERT INTO skills (
                    skill_name,
                    category
                )
                VALUES %s
                ON CONFLICT (skill_name)
                DO UPDATE SET
                    category = EXCLUDED.category
            """, skill_values, page_size=BATCH_SIZE)

        print(f"Unique skills processed: {len(unique_skills):,}")

        # Retrieve skill IDs
        cursor.execute("""
            SELECT skill_name, skill_id
            FROM skills
        """)

        skill_lookup = dict(cursor.fetchall())

        print("\nLoading job-skill relationships...")

        for batch in read_batches(
            DATA_DIR / "historical_job_skills.csv"
        ):

            values = [
                (
                    row["job_id"],
                    skill_lookup[row["skill_name"]]
                )
                for row in batch
            ]

            execute_values(cursor, """
                INSERT INTO job_skills (
                    job_id,
                    skill_id
                )
                VALUES %s
                ON CONFLICT DO NOTHING
            """, values, page_size=BATCH_SIZE)

            relationships_count += len(batch)

            if relationships_count % 100000 == 0:

                print(
                    f"Relationships processed: "
                    f"{relationships_count:,}"
                )

        conn.commit()

        print("\nHISTORICAL LOADING SUMMARY")

        print(f"Jobs processed: {jobs_count:,}")

        print(f"Unique skills: {len(unique_skills):,}")

        print(
            f"Relationships processed: "
            f"{relationships_count:,}"
        )

        print(
            "Execution time:",
            round(time.perf_counter() - start, 2),
            "seconds"
        )

        print("Data loading successful!")

    except Exception:

        conn.rollback()

        print("Loading failed. Transaction rolled back.")

        raise

    finally:

        cursor.close()
        conn.close()


if __name__ == "__main__":
    load_historical()
