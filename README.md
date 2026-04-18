# LondonCrimeAnalysis

An automated ETL pipeline that extracts street-level crime data from the
[data.police.uk](https://data.police.uk) public API for a specified London borough,
transforms it using Pandas, performs data aggregations aligned with client requirements,
and loads the results into a PostgreSQL database. Built following the CRISP-DM methodology
and Cookiecutter Data Science principles.

---
## Business Context

The client is the London city administration, seeking to better understand crime patterns
in order to allocate police resources more effectively. The analysis targets a single London
borough per pipeline run and covers three analytical objectives:

- Most frequent crime types within the borough
- Streets with the highest number of recorded crimes
- Distribution of crime outcomes (e.g. investigation complete, court proceedings, local resolution)

The pipeline is designed to run automatically on a monthly schedule via a Scheduler,
always targeting the latest available month as published by the API.

---
## Project Structure

LondonCrimeAnalysis/
├── data/                        ← defined externally in config.yaml
│   ├── raw/                     ← raw JSON data as returned by the API (one file per borough, overwritten monthly)
│   └── processed/               ← transformed data in Parquet format (one file per borough, overwritten monthly)
├── notebooks/
│   └── explore_api.py           ← exploratory scripts (Data Understanding phase)
├── src/
│   ├── __init__.py
│   ├── extract.py               ← connects to API, fetches and saves raw data
│   ├── transform.py             ← cleans and transforms data using Pandas
│   └── load.py                  ← aggregates data and loads results into PostgreSQL
├── pipeline.py                  ← ETL entry point, orchestrates extract → transform → load
├── logs/
│   └── app.log                  ← runtime log for all pipeline executions
├── config.yaml                  ← external paths for data folders and database connection parameters
├── requirements.txt
└── README.md

> `data/raw` and `data/processed` are stored outside the project directory. Their locations
> are defined in `config.yaml` and created automatically on first run. Each folder contains
> one file per borough, which is overwritten on every pipeline run — ensuring disk usage
> remains constant regardless of how many months the pipeline has been running.

---
## Data Sources

| Source | Description |
|--------|-------------|
| [data.police.uk API](https://data.police.uk/docs/) | Street-level crime records per borough and month |
| [london_boroughs.geojson](https://raw.githubusercontent.com/radoi90/housequest-data/master/london_boroughs.geojson) | Polygon boundaries for all 33 London boroughs |
| [crime-last-updated endpoint](https://data.police.uk/api/crime-last-updated) | Returns the latest available month in the API |

The API publishes data with a delay of several months. The pipeline automatically detects
the latest available month on each run to avoid 404 errors.

---
## Pipeline Overview

`pipeline.py` is the entry point for the entire ETL process. It accepts a `--borough`
argument from the command line and orchestrates the following steps:
1. Load config.yaml                → resolve external paths and database connection parameters
2. Detect latest available month   → crime-last-updated endpoint
3. Check for existing raw file     → skip extract if borough.json already exists
4. extract.get_borough_boundary    → fetch polygon coordinates from GeoJSON
5. extract.fetch_crimes            → POST request to Street level crimes endpoint
6. extract.save_raw                → persist raw JSON to data/raw as borough.json
7. transform.load_raw              → read raw JSON from data/raw
8. transform.transform             → flatten nested structures, select relevant columns
9. transform.save_processed        → persist transformed DataFrame to data/processed as borough.parquet
10. load.get_engine                → create SQLAlchemy engine using database config
11. load.load_crime_by_category    → aggregate by crime type, write to crime_by_category table
12. load.load_crime_by_street      → aggregate by street name, write to crime_by_street table
13. load.load_crime_by_outcome     → aggregate by outcome, write to crime_by_outcome table

Each phase saves its output to disk as a checkpoint. If a later phase fails, the pipeline
can resume from the saved data without re-calling the API.

---
## Configuration

`config.yaml` defines the external storage locations for raw and processed data folders,
and the database connection parameters. Paths are created automatically on first run.
Changing them requires no code changes.

---
## Data Transformation

Raw JSON data returned by the API contains nested structures that are flattened during
the transform phase. The following fields are extracted and retained:

| Final Column | Source | Description |
|-------------|--------|-------------|
| `category` | `category` | Crime type |
| `street_name` | `location.street.name` | Approximate street name |
| `outcome_category` | `outcome_status.category` | Last recorded outcome, or null |
| `month` | `month` | Month of the crime record in YYYY-MM format |

Fields not relevant to the analytical objectives (`id`, `persistent_id`, `context`,
`location_type`, `location_subtype`) are discarded during transformation.

---
## Database Setup

The pipeline writes results into a local PostgreSQL database that simulates the client's
production database. In a production deployment, this would be replaced by the client's
actual database server — only `config.yaml` would need to be updated, with no code changes
required.

Create the database and a dedicated user following the principle of least privilege.
Tables are created automatically by the pipeline on first run via SQLAlchemy.

---
## Running the Pipeline

```bash
python pipeline.py --borough westminster
python pipeline.py --borough camden
```

The `--borough` argument is case-insensitive and must match a valid London borough name.
The pipeline automatically detects the current available month from the API.

### Scheduler Example

To automate monthly execution, configure your Scheduler with one command per borough:

```
0 0 1 * * python /path/to/pipeline.py --borough westminster
0 0 1 * * python /path/to/pipeline.py --borough camden
```

---
## Database Schema

Results are written into three tables in the `london_crime` PostgreSQL database,
one per analytical objective. Tables are replaced on every pipeline run, ensuring
results always reflect the latest available month.

- **crime_by_category** — number of recorded crimes per crime type
- **crime_by_street** — number of recorded crimes per street
- **crime_by_outcome** — distribution of crime outcomes including null values

---
## Analytical Objectives

| # | Objective | Table |
|---|-----------|-------|
| 1 | Most frequent crime types | `crime_by_category` |
| 2 | Streets with most crimes | `crime_by_street` |
| 3 | Distribution of crime outcomes | `crime_by_outcome` |

> Objective 3 was refined during the Data Understanding phase. The original requirement
> (percentage of arrests) was replaced with a full outcome distribution, as the API outcome
> categories require domain knowledge to interpret — which the client possesses.

---
## Methodology

This project follows the [CRISP-DM](https://en.wikipedia.org/wiki/Cross-industry_standard_process_for_data_mining)
process model:

- **Business Understanding** — defined analytical objectives with the client;
  refined twice as data constraints were discovered
- **Data Understanding** — explored API endpoints and GeoJSON structure through
  exploratory scripts in `notebooks/`
- **Data Preparation** — implemented in `transform.py`; informed by full column
  inspection (null values, data types, empty strings, nested structures)
- **Modeling** — aggregations implemented in `load.py`
- **Evaluation** — results validated against original business objectives
- **Deployment** — production ETL pipeline with Scheduler integration,
  writing results to PostgreSQL

---
## Key Design Decisions

**Separation of concerns** — each module has a single responsibility. `extract.py` handles
all API communication, `transform.py` handles all data cleaning, `load.py` handles all
aggregations and database writes. `pipeline.py` only coordinates the sequence.

**File overwrite strategy** — raw and processed files are named by borough only
(e.g. `westminster.json`, `westminster.parquet`) and overwritten on every pipeline run.
This ensures disk usage remains constant over time regardless of how many months the
pipeline has been running.

**Checkpoint approach** — each phase saves its output to disk before the next phase begins.
If a phase fails, the pipeline can resume from the last saved checkpoint without
re-executing previous phases.

**Duplicate prevention** — before calling the API, the pipeline checks whether a raw file
for the current borough already exists. If it does, the extract phase is skipped and the
pipeline proceeds directly to transform.

**Latest month detection** — instead of using `datetime.now()`, the pipeline queries the
`crime-last-updated` endpoint to determine the latest available month. This prevents 404
errors caused by the API's publication delay.

**External data storage** — raw and processed data folders are stored outside the project
and referenced via `config.yaml`. This keeps large data files out of version control and
makes the project portable across machines.

**Least privilege database access** — the pipeline connects to PostgreSQL using a dedicated
user with access only to the `london_crime` database, following the principle of least
privilege.

**Error handling** — all network calls and file operations are wrapped in `try/except`
blocks. Errors are logged to `logs/app.log` before re-raising, ensuring full traceability
without silent failures.

---
## Requirements

```
requests
pandas
pyarrow
pyyaml
sqlalchemy
psycopg2-binary
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---
## Logging

All pipeline events are written to `logs/app.log`. The log format includes timestamp,
log level and message, providing full traceability of every pipeline execution —
from config loading through extract, transform and load phases to pipeline completion.

---
## Notes

- The API returns data at street segment level, not exact addresses, to protect privacy.
- `outcome_category` is null for a portion of records (approximately 15% for Westminster,
  February 2026). These are retained as null rather than dropped, and counted separately
  in the `crime_by_outcome` table.
- Borough names with spaces (e.g. `barking and dagenham`) should be passed quoted
  from the command line.
- The pipeline processes one borough per execution. Multiple boroughs require separate
  Scheduler commands.
- The local PostgreSQL database simulates the client's production database. In a production
  deployment, `config.yaml` would be updated to point to the client's actual database
  server with no code changes required.
