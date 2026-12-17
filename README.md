# CliniSight

CliniSight is a local analytics dashboard for exploring a fixed sample of 5,000 clinical study records from ClinicalTrials.gov. It connects a Pandas cleaning workflow, a relational MySQL database, and an interactive Streamlit interface.

## Project objective

Turn a public registry snapshot into a reproducible dataset and make it easy to compare study phases, recruitment statuses, lead sponsors, conditions, and reported start years.

## Features

| Page | What you can do |
| --- | --- |
| Overview | See the study count, completed and recruiting counts, and total recorded enrollment. Compare the phase and recruitment status distributions. |
| Clinical Trial Explorer | Search titles or conditions, combine phase, status, and sponsor filters, open NCT records, and download the matching rows as CSV. |
| Analytics | Compare the ten most frequent conditions and lead sponsors, reported start years, and recorded enrollment by phase. Hover on the enrollment chart for averages and known-enrollment counts. |

## Technology stack

- Python and Pandas for cleaning and loading the dataset.
- MySQL and `mysql-connector-python` for relational storage and parameterized queries.
- Streamlit and Plotly for the dashboard.
- `python-dotenv` for local database settings. Git and GitHub for version control.

## Dashboard screenshots

### Overview

[![CliniSight Overview with four metrics and two distribution charts](screenshots/overview.png)](screenshots/overview.png)

### Clinical Trial Explorer

[![Trial Explorer showing recruiting studies that match asthma](screenshots/explorer.png)](screenshots/explorer.png)

### Analytics

[![Analytics page showing conditions, sponsors, start years, and enrollment by phase](screenshots/analytics.png)](screenshots/analytics.png)

## Prerequisites

The setup below was tested on Windows with **Python 3.14.0** and **MySQL Community Server 8.0.46**. The five direct Python dependencies are pinned in [requirements.txt](requirements.txt).

- Git and Python available from PowerShell.
- A running local MySQL server, the `mysql` command-line client, and a MySQL account with permission to create and populate the `clinisight` database. If `mysql` is unavailable on `PATH`, call it by its full installation path from the project root.

## Installation and database setup

### 1. Clone the repository and install the dependencies

```powershell
git clone https://github.com/ananya-uniyal/CliniSight
Set-Location CliniSight
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

If PowerShell prevents activation, use `.\.venv\Scripts\python.exe` in place of `python` for the remaining commands, starting with `-m pip install -r requirements.txt`.

### 2. Configure the local MySQL connection

Install MySQL Server and the command-line client if needed. During setup, set a local MySQL password and start the server as a Windows service. [MySQL Windows installation guide](https://dev.mysql.com/doc/refman/8.0/en/windows-installation.html)

Confirm `mysql --version` runs in PowerShell, then create `.env` in the project root.

```powershell
if (-not (Test-Path -LiteralPath '.env')) { Copy-Item -LiteralPath '.env.example' -Destination '.env' }
```

Open `.env` locally and set `DB_HOST`, `DB_PORT`, `DB_USER`, and `DB_PASSWORD` to match your MySQL installation. Keep `DB_NAME=clinisight`. Git ignores `.env`.

### 3. Create the tables and load the data

From the project root, run the schema command and enter your MySQL password when prompted. Use the host, port, and username from your `.env` in place of the example values as needed.

```powershell
mysql --host=localhost --port=3306 --user=root --password --default-character-set=utf8mb4 --execute="source database/schema.sql"
python scripts/load_data.py
```

The cleaned snapshot is included in the repository and is ready to import. The loader writes all three tables in one transaction and refuses a second load into populated tables.

## Run the dashboard

From the project root with the virtual environment active, run the following command.

```powershell
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`. Use the sidebar to switch between the three pages.

## Dataset and collection method

The snapshot was collected on **December 17, 2026**. The API reported a data timestamp of `2026-12-16T10:00:05`. [ClinicalTrials.gov API v2 studies endpoint](https://clinicaltrials.gov/api/v2/studies)

The sample includes 500 records per first-posting year from 2015 through 2024. For each year, the API query selected all records posted from the 8th through the 21st of February, May, August, and November. The query used `filter.advanced=AREA[StudyFirstPostDate]RANGE[start,end]`. All pages were read, and the 125 records with the lowest SHA-256 hashes of their UTF-8 NCT IDs were selected per window. There were no condition, sponsor, phase, type, status, or geography filters. [ClinicalTrials.gov search syntax](https://www.clinicaltrials.gov/find-studies/constructing-complex-search-queries)

[The raw CSV](data/clinical_trials_raw.csv) contains 5,000 selected records and stores API lists as JSON arrays. [The cleaned CSV](data/clinical_trials.csv) also contains 5,000 records. The [data summary](data/clinical_trials_summary.md) documents missingness, distributions, and five example rows.

### Field mapping

API paths are relative to `protocolSection`. [ClinicalTrials.gov data dictionary](https://clinicaltrials.gov/data-api/about-api/study-data-structure)

| Cleaned column | Raw CSV column | API field |
| --- | --- | --- |
| `trial_id` | `NCTId` | `identificationModule.nctId` |
| `title` | `BriefTitle` | `identificationModule.briefTitle` |
| `conditions` | `Condition` | `conditionsModule.conditions` |
| `phase` | `Phase` | `designModule.phases` |
| `status` | `OverallStatus` | `statusModule.overallStatus` |
| `study_type` | `StudyType` | `designModule.studyType` |
| `sponsor_name` | `LeadSponsorName` | `sponsorCollaboratorsModule.leadSponsor.name` |
| `enrollment` | `EnrollmentCount` | `designModule.enrollmentInfo.count` |
| `start_date` | `StartDate` | `statusModule.startDateStruct.date` |
| `completion_date` | `CompletionDate` | `statusModule.completionDateStruct.date` |

The raw CSV also preserves `StudyFirstPostDate` and the enrollment, start date, and completion date type flags. The cleaner normalizes whitespace and categories, validates and deduplicates NCT IDs, and separates multiple conditions with ` | `. Combined phases stay intact. The source `NA` phase becomes `Not Applicable`, and an absent phase stays blank. To regenerate the cleaned CSV from the included raw export, run `python scripts/clean_data.py`.

## Database design

```mermaid
erDiagram
    sponsors ||--o{ trials : sponsors
    trials ||--o{ trial_conditions : has
```

| Table | Rows in the snapshot | Keys |
| --- | ---: | --- |
| `sponsors` | 2,502 | Auto-incrementing `sponsor_id` and unique `sponsor_name` |
| `trials` | 5,000 | Primary key `trial_id` and `sponsor_id` referencing `sponsors` |
| `trial_conditions` | 8,999 | Primary key `(trial_id, condition_name)` and `trial_id` referencing `trials` |

[The schema](database/schema.sql) uses InnoDB and `utf8mb4_0900_bin` to preserve distinct registry strings. Optional fields are stored as SQL `NULL`, and explicit zero enrollment is preserved. Dates are stored as strings to retain `YYYY`, `YYYY-MM`, or `YYYY-MM-DD` exactly at the reported precision.

## Project structure

```text
CliniSight/
├── app.py
├── db.py
├── requirements.txt
├── .env.example
├── .gitignore
├── .streamlit/
│   └── config.toml
├── data/
│   ├── clinical_trials_raw.csv
│   ├── clinical_trials.csv
│   └── clinical_trials_summary.md
├── database/
│   ├── schema.sql
│   └── analytics.sql
├── scripts/
│   ├── clean_data.py
│   └── load_data.py
├── screenshots/
│   ├── overview.png
│   ├── explorer.png
│   └── analytics.png
└── README.md
```

## SQL concepts demonstrated

[analytics.sql](database/analytics.sql) contains independently runnable queries for counts, top-ten rankings, start years, enrollment, and search. It demonstrates `JOIN`, `LEFT JOIN`, `EXISTS`, `GROUP BY`, `HAVING`, `UNION ALL`, and ordered `GROUP_CONCAT`. The Explorer filters are bound as parameters. Condition aggregation gives each study one result row and retains all recorded conditions.

## Dataset and analytical limitations

- Recruitment status reflects the collection snapshot. Reported enrollment mixes actual and estimated registry figures and is summed at the study level. Missing enrollment is excluded from totals and averages.
- Reported start year and first-posting year measure different events. Start-year trends include estimated dates, including one reported start in 2028. The equal first-posting-year quotas and fixed collection windows limit conclusions to this sample.
- Sponsor names and condition terms are registry labels. Rankings count exact cleaned labels, so variants can appear separately. Study counts can overlap across condition categories because one study can list several conditions.
