# Job Intelligent Maroc

Data platform that collects data job offers published in Morocco, models them in a PostgreSQL warehouse and serves them through a Power BI dashboard and a job-recommendation API.

**Question it answers:** which data skills do Moroccan recruiters ask for, in which cities, for which contracts — and which offers match a given candidate?

![Python](https://img.shields.io/badge/Python-3.11-blue) ![Airflow](https://img.shields.io/badge/Airflow-2.10-017CEE) ![dbt](https://img.shields.io/badge/dbt-1.8-FF694B) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![Power BI](https://img.shields.io/badge/Power%20BI-F2C811)

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        R[ReKrute]
        D[Dreamjob]
        I[Indeed]
        L[LinkedIn]
    end

    subgraph Airflow["Airflow DAG: job_intelligent_pipeline"]
        S[Python scrapers<br/>requests / BeautifulSoup / Selenium]
        T[dbt run]
    end

    subgraph PG["PostgreSQL warehouse"]
        B[(bronze<br/>raw tables per source)]
        SV[(silver<br/>stg_* + jobs_unified)]
        G[(gold<br/>star schema)]
    end

    R & D & I & L --> S --> B --> T
    T --> SV --> G
    G --> PBI[Power BI dashboard]
    G --> API[FastAPI<br/>recommendation API] --> UI[React front end]
```

## Data pipeline

### 1. Ingestion — `scrapers/` → `bronze`
- One scraper per source. Indeed is scraped with Selenium (dynamic pages); ReKrute, Dreamjob and LinkedIn (public guest endpoints) with `requests` + BeautifulSoup.
- **Incremental loading:** before inserting, each scraper loads the URLs already stored in its bronze table and skips them, then keeps paginating until it reaches its target of new offers.
- Raw rows are appended to `bronze.<source>_raw` with a `scraped_at` timestamp.

### 2. Cleaning and unification — `dbt_project/models/silver`
- `stg_rekrute`, `stg_dreamjob`, `stg_indeed`, `stg_linkedin`: map each source to the same columns (title, company, city, contract, experience, education, description…).
- `jobs_unified`: `UNION ALL` of the four sources, deduplicated by URL with `ROW_NUMBER()` (the most recent scrape is kept), plus completeness flags (`has_company`, `has_city`, …) and description length.

### 3. Analytical model — `dbt_project/models/gold`
Star schema consumed by Power BI and by the API:

| Model | Grain / role |
|---|---|
| `fct_jobs` | one row per unique job offer, foreign keys to every dimension, **data-quality score (0–100)** based on field completeness |
| `dim_city`, `dim_company`, `dim_contract`, `dim_education`, `dim_experience`, `dim_source`, `dim_date` | descriptive dimensions |
| `dim_skill` | skill catalog: canonical name, category (language, big data, cloud, BI…) and detection regex |
| `bridge_job_skill` | many-to-many link between offers and skills, detected by regex on title + description |

### 4. Orchestration — `airflow/dags/job_intelligent_pipeline.py`
`start → scrape_rekrute → scrape_dreamjob → scrape_indeed → scrape_linkedin → dbt_run → end`
Tasks run sequentially (one browser at a time), with one retry and a timeout per task.

### 5. Recommendation API — `recommendation/`
- **FastAPI** backend: registration and login (bcrypt-hashed passwords, JWT), candidate profile storage, recommendations.
- **Scoring:** TF-IDF (unigrams + bigrams) on job and profile text, cosine similarity, plus a bonus when city, contract type or experience level match. Title and skills are weighted higher than the description.
- **React** front end to fill in a profile and browse the top matches.

| Endpoint | Description |
|---|---|
| `POST /auth/register`, `POST /auth/login` | account creation and JWT login |
| `GET` / `POST /profile` | read or save the candidate profile |
| `POST /recommend` | top offers for a profile sent in the request |
| `POST /recommend/from-profile` | top offers for the saved profile |
| `GET /jobs/count`, `GET /jobs/recent` | warehouse statistics |
| `GET /health` | health check |

---

## Project structure

```
job-intelligent-maroc/
├── airflow/                 # Airflow image (Chrome + scraper deps) and DAG
│   └── dags/job_intelligent_pipeline.py
├── scrapers/                # one scraper per source + DB config
├── dbt_project/
│   └── models/
│       ├── silver/          # stg_* and jobs_unified
│       └── gold/            # facts, dimensions, bridges
├── sql/init_db.sql          # creates bronze / silver / gold schemas
├── recommendation/
│   ├── backend/             # FastAPI + recommender
│   └── frontend/            # React app
├── powerbi/                 # Power BI report
└── docker-compose.yaml
```

## Getting started

### Prerequisites
Docker and Docker Compose, Python 3.11, Node.js 18+, a PostgreSQL 16 database.

### 1. Configure the environment
```bash
cp .env.example .env        # then fill in your own values
```

```dotenv
# .env.example
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=change_me
JWT_SECRET_KEY=generate_a_long_random_string
```

Copy `scrapers/profiles.example.yml` to `scrapers/profiles.yml` for dbt (the real file is not versioned).

### 2. Create the schemas
```bash
psql -h $DB_HOST -U $DB_USER -d $DB_NAME -f sql/init_db.sql
```

### 3. Run the pipeline with Airflow
```bash
cd airflow
docker compose up -d --build
```
Open http://localhost:8082 and trigger the `job_intelligent_pipeline` DAG.

To run the steps by hand instead:
```bash
pip install -r requirements.txt
cd scrapers && python rekrute_scraper.py      # same for the other sources
cd ../dbt_project && dbt run --profiles-dir ../scrapers
```

### 4. Start the recommendation app
```bash
cd recommendation/backend
pip install -r requirements.txt
uvicorn main:app --reload          # http://localhost:8000/docs

cd ../frontend
npm install && npm start           # http://localhost:3000
```

---

## Roadmap
- Daily schedule for the DAG instead of manual triggering
- dbt tests (`unique`, `not_null`, `relationships`) on silver and gold models
- NLP-based skill extraction to catch synonyms the regex misses
- CI pipeline running `dbt build` on each push

## Author
**Hafsa El-Mahdi** — Data Engineering student, ENSAH
[Portfolio](https://hafsaelmahdi.me) · [LinkedIn](https://linkedin.com/in/hafsa-el-mahdi) · [GitHub](https://github.com/HAFSAING)
