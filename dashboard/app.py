
import streamlit as st
import plotly.express as px

from database import run_query

st.set_page_config(
    page_title="Job Market Intelligence",
    page_icon="📊",
    layout="wide"
)

TECH_CATEGORIES = [
    "Programming",
    "Database",
    "Cloud",
    "Big Data",
    "Data Engineering",
    "Visualization",
    "Machine Learning",
    "DevOps"
]


@st.cache_data(ttl=300)
def query(sql, params=None):

    return run_query(sql, params)


st.title("Job Market Intelligence")

st.caption(
    "Historical job advertisements and API samples | "
    "Skill demand, experience and career insights"
)

# Sidebar filters

st.sidebar.header("Filters")

source = st.sidebar.selectbox(
    "Data source",
    ["All Sources", "Naukri", "Youth4work"]
)

role = st.sidebar.selectbox(
    "Job role",
    [
        "All Roles",
        "Data Engineer",
        "Data Analyst",
        "Data Scientist",
        "Software Engineer",
        "Software Developer"
    ]
)

experience = st.sidebar.selectbox(
    "Minimum experience",
    [
        "All Levels",
        "0-1 years",
        "2-3 years",
        "4-5 years",
        "6+ years",
        "Not specified"
    ]
)

conditions = ["TRUE"]
params = []

if source != "All Sources":

    conditions.append("j.source = %s")
    params.append(source)

if role != "All Roles":

    conditions.append("j.title ILIKE %s")
    params.append(f"%{role}%")

experience_filters = {
    "0-1 years": "j.experience_min BETWEEN 0 AND 1",
    "2-3 years": "j.experience_min BETWEEN 2 AND 3",
    "4-5 years": "j.experience_min BETWEEN 4 AND 5",
    "6+ years": "j.experience_min >= 6",
    "Not specified": "j.experience_min IS NULL"
}

if experience in experience_filters:

    conditions.append(
        experience_filters[experience]
    )

where_clause = " AND ".join(conditions)


# Summary metrics

summary = query(f"""
    SELECT
        COUNT(*) AS total_jobs,
        COUNT(DISTINCT NULLIF(TRIM(j.company), ''))
            AS companies,
        COUNT(*) FILTER (
            WHERE j.experience_min BETWEEN 0 AND 1
        ) AS entry_level,
        MIN(j.posted_date) AS earliest_date,
        MAX(j.posted_date) AS latest_date
    FROM jobs j
    WHERE {where_clause}
""", params)

stats = summary.iloc[0]

col1, col2, col3 = st.columns(3)

col1.metric(
    "Job Advertisements",
    f"{stats['total_jobs']:,}"
)

col2.metric(
    "Companies",
    f"{stats['companies']:,}"
)

col3.metric(
    "0-1 Year Minimum Experience",
    f"{stats['entry_level']:,}"
)

st.caption(
    f"Source date range: "
    f"{stats['earliest_date']} to "
    f"{stats['latest_date']}"
)

if stats["total_jobs"] == 0:

    st.warning("No jobs match the selected filters.")
    st.stop()


overview, intelligence, matching = st.tabs([
    "Market Overview",
    "Skill Intelligence",
    "Skill Gap Analyzer"
])


# TAB 1: MARKET OVERVIEW

with overview:

    cities = query(f"""
        SELECT
            TRIM(location) AS city,
            COUNT(DISTINCT j.job_id) AS total_jobs
        FROM jobs j
        CROSS JOIN LATERAL
            UNNEST(STRING_TO_ARRAY(j.city, ','))
            AS location
        WHERE {where_clause}
            AND TRIM(location) <> ''
        GROUP BY TRIM(location)
        ORDER BY total_jobs DESC
        LIMIT 15
    """, params)

    companies = query(f"""
        SELECT
            j.company,
            COUNT(*) AS total_jobs
        FROM jobs j
        WHERE {where_clause}
            AND NULLIF(TRIM(j.company), '') IS NOT NULL
        GROUP BY j.company
        ORDER BY total_jobs DESC
        LIMIT 10
    """, params)

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            cities,
            x="total_jobs",
            y="city",
            orientation="h",
            title="Top Job Locations"
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.caption(
            "Multi-location jobs can count in more "
            "than one location."
        )

    with right:

        fig = px.bar(
            companies,
            x="total_jobs",
            y="company",
            orientation="h",
            title="Companies by Advertisement Count"
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    experience_data = query(f"""
        SELECT
            CASE
                WHEN j.experience_min IS NULL
                    THEN 'Not specified'
                WHEN j.experience_min <= 1
                    THEN '0-1 years'
                WHEN j.experience_min <= 3
                    THEN '2-3 years'
                WHEN j.experience_min <= 5
                    THEN '4-5 years'
                ELSE '6+ years'
            END AS experience_level,
            COUNT(*) AS total_jobs
        FROM jobs j
        WHERE {where_clause}
        GROUP BY 1
    """, params)

    fig = px.pie(
        experience_data,
        names="experience_level",
        values="total_jobs",
        title="Minimum Experience Distribution",
        hole=0.4
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# TAB 2: SKILL INTELLIGENCE

with intelligence:

    skill_data = query(f"""
        SELECT
            s.skill_name,
            s.category,
            COUNT(DISTINCT j.job_id) AS job_count
        FROM jobs j
        JOIN job_skills js
            ON j.job_id = js.job_id
        JOIN skills s
            ON js.skill_id = s.skill_id
        WHERE {where_clause}
            AND s.category = ANY(%s)
        GROUP BY s.skill_name, s.category
        ORDER BY job_count DESC
        LIMIT 20
    """, params + [TECH_CATEGORIES])

    if not skill_data.empty:

        display_names = {
            "Javascript": "JavaScript",
            "Mysql": "MySQL",
            "Mongodb": "MongoDB",
            "Gcp": "GCP",
            "Etl": "ETL"
        }

        skill_data["skill_name"] = (
            skill_data["skill_name"]
            .replace(display_names)
        )

        skill_data["demand_percentage"] = (
            skill_data["job_count"]
            / stats["total_jobs"] * 100
        ).round(2)

        fig = px.bar(
            skill_data,
            x="job_count",
            y="skill_name",
            color="category",
            orientation="h",
            title="Most Requested Technical Skills",
            hover_data=["demand_percentage"]
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            skill_data,
            hide_index=True,
            use_container_width=True
        )

    st.subheader("Frequently Requested Skill Pairs")

    pairs = query(f"""
        SELECT
            s1.skill_name || ' + ' ||
            s2.skill_name AS skill_pair,
            COUNT(*) AS job_count
        FROM jobs j
        JOIN job_skills a
            ON j.job_id = a.job_id
        JOIN job_skills b
            ON a.job_id = b.job_id
            AND a.skill_id < b.skill_id
        JOIN skills s1
            ON a.skill_id = s1.skill_id
        JOIN skills s2
            ON b.skill_id = s2.skill_id
        WHERE {where_clause}
            AND s1.category = ANY(%s)
            AND s2.category = ANY(%s)
        GROUP BY s1.skill_name, s2.skill_name
        ORDER BY job_count DESC
        LIMIT 15
    """, params + [
        TECH_CATEGORIES,
        TECH_CATEGORIES
    ])

    fig = px.bar(
        pairs,
        x="job_count",
        y="skill_pair",
        orientation="h"
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# TAB 3: SKILL GAP ANALYZER

with matching:

    st.subheader("Find Your Skill Gaps")

    available = query("""
        SELECT DISTINCT s.skill_name
        FROM skills s
        JOIN job_skills js
            ON s.skill_id = js.skill_id
        WHERE s.category = ANY(%s)
        ORDER BY s.skill_name
    """, [TECH_CATEGORIES])

    skill_options = available[
        "skill_name"
    ].tolist()

    known_skills = st.multiselect(
        "Select the skills you know",
        skill_options
    )

    if known_skills:

        missing = query(f"""
            SELECT
                s.skill_name,
                COUNT(DISTINCT j.job_id) AS job_count
            FROM jobs j
            JOIN job_skills js
                ON j.job_id = js.job_id
            JOIN skills s
                ON js.skill_id = s.skill_id
            WHERE {where_clause}
                AND s.category = ANY(%s)
                AND NOT (s.skill_name = ANY(%s))
            GROUP BY s.skill_name
            ORDER BY job_count DESC
            LIMIT 10
        """, params + [
            TECH_CATEGORIES,
            known_skills
        ])

        st.subheader("Recommended Skills to Learn")

        fig = px.bar(
            missing,
            x="job_count",
            y="skill_name",
            orientation="h"
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader(
            "Best Matching Advertisements"
        )

        matched_jobs = query(f"""
            WITH matches AS (
                SELECT
                    j.job_id,
                    j.title,
                    j.company,
                    j.city,
                    j.posted_date,

                    COUNT(*) AS tracked_skills,

                    COUNT(*) FILTER (
                        WHERE s.skill_name = ANY(%s)
                    ) AS matched_skills,

                    STRING_AGG(
                        s.skill_name, ', '
                        ORDER BY s.skill_name
                    ) FILTER (
                        WHERE NOT (
                            s.skill_name = ANY(%s)
                        )
                    ) AS missing_skills

                FROM jobs j
                JOIN job_skills js
                    ON j.job_id = js.job_id
                JOIN skills s
                    ON js.skill_id = s.skill_id

                WHERE {where_clause}
                    AND s.category = ANY(%s)

                GROUP BY
                    j.job_id, j.title,
                    j.company, j.city,
                    j.posted_date
            )

            SELECT
                title,
                company,
                city,
                posted_date,
                tracked_skills,
                matched_skills,
                ROUND(
                    100.0 * matched_skills
                    / tracked_skills, 2
                ) AS match_percentage,
                COALESCE(
                    missing_skills, 'None'
                ) AS missing_skills
            FROM matches
            WHERE tracked_skills >= 3
                AND matched_skills > 0
            ORDER BY match_percentage DESC,
                     matched_skills DESC,
                     posted_date DESC NULLS LAST
            LIMIT 25

        """, [
            known_skills,
            known_skills
        ] + params + [TECH_CATEGORIES])

        st.dataframe(
            matched_jobs,
            use_container_width=True,
            hide_index=True
        )

        st.info(
            "Match percentage measures recognized "
            "technical skill coverage only. "
            "It does not represent hiring probability "
            "or current job availability."
        )

    else:

        st.info(
            "Select your skills to begin the analysis."
        )
