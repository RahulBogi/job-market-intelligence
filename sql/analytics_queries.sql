--Most demanded technical skills
SELECT
    s.skill_name,
    s.category,
    COUNT(DISTINCT js.job_id) AS job_count,
    ROUND(
        100.0 * COUNT(DISTINCT js.job_id)
        / NULLIF((SELECT COUNT(*) FROM jobs), 0),
        2
    ) AS demand_percentage
FROM skills s
JOIN job_skills js
    ON s.skill_id = js.skill_id
WHERE s.category IN (
    'Programming',
    'Database',
    'Cloud',
    'Big Data',
    'Data Engineering',
    'Visualization',
    'Machine Learning',
    'DevOps'
)
GROUP BY s.skill_name, s.category
ORDER BY job_count DESC
LIMIT 20;

--Cities with the most job listings
SELECT
    city,
    COUNT(*) AS total_jobs
FROM jobs
WHERE city IS NOT NULL
    AND TRIM(city) <> ''
GROUP BY city
ORDER BY total_jobs DESC
LIMIT 15;

--Job distribution by experience
SELECT
    CASE
        WHEN experience_min IS NULL
            THEN 'Not specified'
        WHEN experience_min <= 1
            THEN '0-1 years'
        WHEN experience_min <= 3
            THEN '2-3 years'
        WHEN experience_min <= 5
            THEN '4-5 years'
        ELSE '6+ years'
    END AS experience_level,

    COUNT(*) AS total_jobs

FROM jobs
GROUP BY 1
ORDER BY total_jobs DESC;

--Companies with the most job advertisements
SELECT
    company,
    COUNT(*) AS total_jobs
FROM jobs
WHERE company IS NOT NULL
    AND TRIM(company) <> ''
GROUP BY company
ORDER BY total_jobs DESC
LIMIT 15;

--Technical skills requested by entry-level jobs
SELECT
    s.skill_name,
    COUNT(DISTINCT j.job_id) AS job_count
FROM jobs j
JOIN job_skills js
    ON j.job_id = js.job_id
JOIN skills s
    ON js.skill_id = s.skill_id
WHERE j.experience_min BETWEEN 0 AND 1
    AND s.category IN (
        'Programming',
        'Database',
        'Cloud',
        'Big Data',
        'Data Engineering',
        'Visualization',
        'Machine Learning',
        'DevOps'
    )
GROUP BY s.skill_name
ORDER BY job_count DESC
LIMIT 20;

--Skills frequently requested together
SELECT
    s1.skill_name AS skill_1,
    s2.skill_name AS skill_2,
    COUNT(*) AS jobs_requiring_both
FROM job_skills js1
JOIN job_skills js2
    ON js1.job_id = js2.job_id
    AND js1.skill_id < js2.skill_id
JOIN skills s1
    ON js1.skill_id = s1.skill_id
JOIN skills s2
    ON js2.skill_id = s2.skill_id
WHERE s1.category IN (
    'Programming', 'Database',
    'Cloud', 'Big Data', 'Data Engineering'
)
AND s2.category IN (
    'Programming', 'Database',
    'Cloud', 'Big Data', 'Data Engineering'
)
GROUP BY s1.skill_name, s2.skill_name
ORDER BY jobs_requiring_both DESC
LIMIT 20;

--Top five technical skills in each category
WITH skill_demand AS (
    SELECT
        s.category,
        s.skill_name,
        COUNT(js.job_id) AS job_count
    FROM skills s
    JOIN job_skills js
        ON s.skill_id = js.skill_id
    WHERE s.category IN (
        'Programming', 'Database',
        'Cloud', 'Big Data',
        'Data Engineering', 'Visualization',
        'Machine Learning', 'DevOps'
    )
    GROUP BY s.category, s.skill_name
),
ranked_skills AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY category
            ORDER BY job_count DESC, skill_name
        ) AS skill_rank
    FROM skill_demand
)
SELECT *
FROM ranked_skills
WHERE skill_rank <= 5
ORDER BY category, skill_rank;

--Candidate skill matching
WITH job_match AS (
    SELECT
        j.job_id,
        j.title,
        j.company,
        j.experience_min,

        COUNT(*) AS tracked_skills,

        COUNT(*) FILTER (
            WHERE s.skill_name IN (
                'Python',
                'SQL',
                'PostgreSQL',
                'Airflow',
                'Docker',
                'dbt'
            )
        ) AS matched_skills

    FROM jobs j
    JOIN job_skills js
        ON j.job_id = js.job_id
    JOIN skills s
        ON js.skill_id = s.skill_id

    WHERE j.experience_min BETWEEN 0 AND 1
        AND s.category IN (
            'Programming', 'Database',
            'Cloud', 'Big Data',
            'Data Engineering', 'Visualization',
            'Machine Learning', 'DevOps'
        )

    GROUP BY
        j.job_id,
        j.title,
        j.company,
        j.experience_min
)
SELECT *,
    ROUND(
        100.0 * matched_skills
        / NULLIF(tracked_skills, 0),
        2
    ) AS match_percentage
FROM job_match
WHERE tracked_skills >= 3
ORDER BY match_percentage DESC,
         tracked_skills DESC
LIMIT 20;



