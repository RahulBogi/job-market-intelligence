import os
import sys
import logging
import subprocess
import time

from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env", override=True)

LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "pipeline.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)


def run_step(script):

    logging.info("Starting: %s", script)

    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / script)
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"}
    )

    if result.stdout:
        logging.info(result.stdout.strip())

    if result.returncode != 0:

        logging.error("%s failed", script)

        raise RuntimeError(
            f"Pipeline step failed: {script}"
        )

    logging.info("Completed: %s", script)


def run_pipeline():

    start = time.perf_counter()

    logging.info("Pipeline execution started")

    try:

        enabled = os.getenv(
            "ENABLE_API_COLLECTION", "false"
        ).lower() == "true"

        if enabled:
            run_step("extract_youth4work.py")

        else:
            logging.info(
                "API collection disabled. "
                "Using existing local sample."
            )

        run_step("transform_jobs.py")

        run_step("load_jobs.py")

        logging.info(
            "Pipeline completed in %.2f seconds",
            time.perf_counter() - start
        )

    except Exception:
        logging.exception("Pipeline failed")
        sys.exit(1)


if __name__ == "__main__":
    run_pipeline()