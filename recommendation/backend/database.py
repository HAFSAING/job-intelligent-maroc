from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import os

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '..', '.env'))

DATABASE_URL = (
    f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME')}"
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=280,
    pool_size=3,
    max_overflow=5,
    connect_args={"connect_timeout": 10}
)

def get_all_jobs():
    query = text("""
        SELECT 
            j.job_id, j.job_title, j.summary, j.description,
            j.url, j.posted_date_raw, j.search_keyword,
            dc.city_normalized      AS city_name,
            dco.company             AS company_name,
            dct.contract_normalized AS contract_label,
            de.education_normalized AS education_label,
            dex.experience_category,
            ds.source_name,
            STRING_AGG(DISTINCT dsk.skill_name, ', ') AS skills
        FROM gold.fct_jobs j
        LEFT JOIN gold.dim_city dc        ON j.city_id       = dc.city_id
        LEFT JOIN gold.dim_company dco    ON j.company_id    = dco.company_id
        LEFT JOIN gold.dim_contract dct   ON j.contract_id   = dct.contract_id
        LEFT JOIN gold.dim_education de   ON j.education_id  = de.education_id
        LEFT JOIN gold.dim_experience dex ON j.experience_id = dex.experience_id
        LEFT JOIN gold.dim_source ds      ON j.source_id     = ds.source_id
        LEFT JOIN gold.bridge_job_skill b ON j.job_id        = b.job_id
        LEFT JOIN gold.dim_skill dsk      ON b.skill_id      = dsk.skill_id
        GROUP BY
            j.job_id, j.job_title, j.summary, j.description, j.url,
            j.posted_date_raw, j.search_keyword,
            dc.city_normalized, dco.company, dct.contract_normalized,
            de.education_normalized, dex.experience_category, ds.source_name
    """)
    with engine.connect() as conn:
        result = conn.execute(query)
        return [dict(row._mapping) for row in result]