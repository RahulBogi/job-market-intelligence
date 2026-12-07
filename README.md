# Job Market Intelligence

I started this project while looking for data engineering jobs and trying to figure out which technical skills companies commonly ask for.

The idea was to collect job advertisements from different sources, clean the data, store it in PostgreSQL and build a dashboard where users can explore skill requirements and compare them with their own skills.

## Tech Stack

Python, PostgreSQL, SQL, Pandas, REST APIs, Docker, Streamlit, Plotly

## Project Workflow

```mermaid
flowchart LR
    A[REST API] --> C[Python]
    B[Historical JSONL Data] --> C
    C --> D[Clean and Normalize]
    D --> E[PostgreSQL]
    E --> F[SQL Analytics]
    F --> G[Streamlit Dashboard]
```

## Dataset

I initially experimented with Adzuna and Jooble APIs but ran into request limits and access issues. Youth4work worked for collecting a small sample, but the number of available records was not enough for meaningful analysis.

I then integrated two historical Naukri datasets covering software engineering and data science job advertisements.

| Metric | Count |
|---|---:|
| Raw historical records | 103,657 |
| Historical jobs after transformation | 96,659 |
| Total jobs across both loaded sources | 96,668 |
| Distinct company names | 20,819 |
| Unique skill tags | 20,254 |
| Job-skill relationships | 734,379 |

The original historical files were around 192 MB. After selecting the required fields and transforming the data, the output files occupied approximately 52 MB.

## Data Processing

The APIs and historical datasets have different field names and structures, so I converted them into a common format before loading them into the database.

Some of the transformations include:

- Removing repeated job IDs across historical datasets.
- Standardizing skill names such as Core Java and AWS Developer.
- Extracting minimum and maximum experience from text.
- Removing repeated skills within each advertisement.
- Handling missing experience requirements and invalid dates.
- Standardizing location names.

The historical JSONL files are processed line by line to avoid loading the entire raw dataset into memory.

## Database

The database contains three tables: `jobs`, `skills` and `job_skills`.

```mermaid
erDiagram
    JOBS ||--o{ JOB_SKILLS : has
    SKILLS ||--o{ JOB_SKILLS : associated_with
```

I separated skills from job records because a job can require multiple skills, and the same skill can appear in thousands of jobs.

For historical ingestion, I used `psycopg2.extras.execute_values()` to insert records in batches of 1,000 rather than executing individual INSERT statements.

The historical loading operation processed 96,659 jobs and 734,313 job-skill relationships in 28.07 seconds on my local machine.

UPSERT operations and primary key constraints prevent duplicate records when the same data is loaded again. I verified this by loading the API sample twice and checking that the table counts remained unchanged.

## Pipeline Automation

Initially, I was running the extraction, transformation and loading scripts separately. I later combined them into a single pipeline that executes each step in sequence and stops if any step fails.

The pipeline is scheduled to run daily at 9 AM using Windows Task Scheduler. Each execution is recorded in a log file along with its execution time and status.

API collection is configurable through an environment variable. When enabled, the pipeline can fetch advertisements from Youth4work, process them and load them into PostgreSQL. When disabled, it uses the existing local sample.

I tested incremental ingestion by introducing a synthetic job advertisement, running the scheduled pipeline and checking whether the new job appeared in the database and dashboard. Repeated execution was also tested for duplicate prevention. The synthetic record was removed after testing.

Recurring API collection is disabled by default and should only be enabled when permitted by the API provider. PostgreSQL must be running for scheduled executions.

## Dashboard

### Market Overview

Job distribution by location, company and minimum experience, with filters for job role, experience and data source.

![Market Overview](docs/screenshots/market_overview.png)

![Experience Distribution](docs/screenshots/experience_distribution.png)

### Skill Intelligence

Shows commonly requested technical skills and how often different skills appear together in job advertisements.

![Skill Demand](docs/screenshots/skill_intelligence.png)

![Skill Combinations](docs/screenshots/skill_pairs.png)

### Skill Gap Analyzer

Users can select the skills they know and receive recommendations based on the remaining skills requested in the selected job dataset.

![Skill Recommendations](docs/screenshots/skill_gap_analyzer.png)

The application also ranks historical job advertisements based on how many of their recognized technical skills match the user's selection.

![Job Matching](docs/screenshots/job_matching.png)

The matching score measures skill coverage only. It does not indicate hiring probability or whether a vacancy is still active.

## A Few Findings

From the collected dataset:

- JavaScript appeared in 17,920 advertisements.
- Python appeared in 7,601 advertisements.
- Python and SQL appeared together in 1,458 advertisements.
- 17,040 advertisements specified a minimum experience requirement of zero or one year.
- Bengaluru had the highest number of location mentions.

The SQL queries used for this analysis are available in `sql/analytics_queries.sql`.

## Problems I Ran Into

One issue during historical ingestion was that some location strings exceeded the VARCHAR limit I had originally defined in PostgreSQL. The transaction failed and rolled back without affecting the existing records.

I changed the affected columns to TEXT and successfully loaded the dataset.

Another issue was an unexpected posting date of January 1, 1970, which was distorting the dashboard's date range. I treated these dates as missing values and updated the transformation logic.

API access limitations were also the reason I changed the project from an API-only pipeline to a combination of API samples and historical datasets.

## Folder Structure

```text
job-market-intelligence/
├── scripts/          # Extraction, profiling, transformation and loading
├── sql/              # Database setup and analytical queries
├── dashboard/        # Streamlit application
├── docs/
│   └── screenshots/
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## Running Locally

Requirements: Python 3.12, Docker Desktop and Git.

Create a virtual environment and install the dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create the environment file and configure the database credentials.

```powershell
Copy-Item .env.example .env
docker compose up -d
```

Initialize the database.

```powershell
docker cp sql/setup_database.sql job_market_postgres:/tmp/setup_database.sql

docker exec job_market_postgres psql -U job_market_user -d job_market_db -v ON_ERROR_STOP=1 -f /tmp/setup_database.sql
```

The above command assumes the default database name and user from `.env.example`.

Download the historical dataset and place the following files inside `data/historical/`:

- `naukri_data_scientist.jsonl`
- `naukri_software_engineer.jsonl`

Transform and load the data.

```powershell
python scripts/transform_historical.py
python scripts/load_historical.py
```

Start the dashboard.

```powershell
python -m streamlit run dashboard/app.py
```

Open http://localhost:8501.

The API sample is optional, so the historical pipeline can run without API credentials.

## Data Sources

- [Naukri Jobs Dataset](https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset)
- [Youth4work API](https://mcp.youth4work.com/docs)

The historical dataset is listed under the CC BY-NC 4.0 license by its publisher. Original datasets, API responses and credentials are not included in this repository.

## Limitations

The majority of the data comes from historical advertisements, so the results should not be interpreted as current hiring statistics.

Skill classification uses a manually maintained mapping rather than NLP or machine learning. Some technical skills may therefore remain uncategorized.

Scheduled ingestion is implemented, but recurring API collection is disabled until the intended usage is permitted.