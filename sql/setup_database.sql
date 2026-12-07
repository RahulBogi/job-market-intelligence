
CREATE TABLE IF NOT EXISTS jobs (

    job_id VARCHAR(100) PRIMARY KEY,

    source VARCHAR(50) NOT NULL,

    original_title TEXT,

    title TEXT NOT NULL,

    company TEXT,

    city TEXT,

    employment_type TEXT,

    experience_min INTEGER,

    experience_max INTEGER,

    posted_date DATE,

    url TEXT,

    loaded_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CHECK (experience_min >= 0),

    CHECK (experience_max >= 0),

    CHECK (experience_max >= experience_min)

);


CREATE TABLE IF NOT EXISTS skills (

    skill_id SERIAL PRIMARY KEY,

    skill_name TEXT UNIQUE NOT NULL,

    category VARCHAR(100) NOT NULL

);


CREATE TABLE IF NOT EXISTS job_skills (

    job_id VARCHAR(100) REFERENCES jobs(job_id),

    skill_id INTEGER REFERENCES skills(skill_id),

    PRIMARY KEY (job_id, skill_id)

);


CREATE INDEX IF NOT EXISTS idx_jobs_city
ON jobs(city);

CREATE INDEX IF NOT EXISTS idx_jobs_posted_date
ON jobs(posted_date);

CREATE INDEX IF NOT EXISTS idx_job_skills_skill
ON job_skills(skill_id);
