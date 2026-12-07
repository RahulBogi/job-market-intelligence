import sys
import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

from db_connection import get_connection


def run_query(query, params=None):

    conn = get_connection()

    try:

        with conn.cursor() as cursor:

            cursor.execute(query, params)

            rows = cursor.fetchall()

            columns = [
                col[0]
                for col in cursor.description
            ]

        return pd.DataFrame(
            rows,
            columns=columns
        )

    finally:

        conn.close()