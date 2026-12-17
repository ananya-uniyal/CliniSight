# CliniSight

CliniSight is a clinical trial analytics dashboard project. Its goal is to make clinical trial records easier to explore and summarize by phase, recruitment status, and time period.

## Technology stack

- Python and Pandas for data preparation
- MySQL and `mysql-connector-python` for storage and queries
- Streamlit and Plotly for the dashboard and charts
- `python-dotenv` for local configuration
- Git and GitHub for version control

## Dashboard

- **Overview** shows study totals, completed and recruiting counts, recorded enrollment, and phase and status distributions.
- **Clinical Trial Explorer** searches study titles and medical conditions, combines phase, status, and lead sponsor filters, and exports the matching records as CSV. NCT IDs open the registry study pages.
- **Analytics** shows the ten most frequent conditions and lead sponsors, studies by reported start year, and recorded enrollment by phase.

### Run locally

With the virtual environment active and the [MySQL setup](#mysql-setup-and-ingestion) complete, run this command from the project root.

```sh
python -m streamlit run app.py
```

Open the local address printed by Streamlit, usually `http://localhost:8501`.

## Development status

M0 established the project structure, M1 prepared the registry sample, and M2 loaded it into MySQL. M3 added the analytics queries and Python data access. M4 delivers the three-page Streamlit dashboard.

## Dataset

ClinicalTrials.gov is the source of this one-time export. The data was collected on **December 17, 2026** using the [public API v2 studies endpoint](https://clinicaltrials.gov/api/v2/studies). The API reported a data timestamp of `2026-12-16T10:00:05`.

The sample contains **5,000 records**, with 500 from each first-posting year from 2015 through 2024. In each year, `StudyFirstPostDate` was filtered to the 8th–21st of February, May, August, and November using `filter.advanced=AREA[StudyFirstPostDate]RANGE[start,end]`. All pages in each window were searched, and the 125 records with the lowest SHA-256 hashes of their UTF-8 NCT IDs were selected. The query applied no condition, sponsor, phase, study type, status, or geography filters. See the [ClinicalTrials.gov search syntax](https://www.clinicaltrials.gov/find-studies/constructing-complex-search-queries).

The selected API fields were flattened to [clinical_trials_raw.csv](data/clinical_trials_raw.csv), with list fields saved as JSON arrays. [clinical_trials.csv](data/clinical_trials.csv) contains **5,000 cleaned records**. The [data summary](data/clinical_trials_summary.md) shows missingness, distributions, and five sample records.

### Field mapping

API paths below are relative to `protocolSection`. See the [ClinicalTrials.gov data dictionary](https://clinicaltrials.gov/data-api/about-api/study-data-structure).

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

The raw CSV also keeps `StudyFirstPostDate` from `statusModule.studyFirstPostDateStruct.date` for checking the sample. `EnrollmentType`, `StartDateType`, and `CompletionDateType` come from the `type` property of the corresponding enrollment and date objects above.

### Cleaning and limitations

- The cleaner normalizes whitespace and category labels, drops missing or malformed NCT IDs, and keeps the first row for each valid NCT ID.
- Conditions are kept in source order and joined with ` | `. Combined phases use `/`, as in `Phase 1/Phase 2`. A source `NA` phase becomes `Not Applicable`, and an absent phase stays blank.
- Enrollment is a nullable non-negative integer. Explicit zeroes stay zero. Dates use `YYYY`, `YYYY-MM`, or `YYYY-MM-DD` at the reported precision, and missing or invalid values are blank. Missing optional fields do not cause a study to be dropped.
- Enrollment and dates can be actual or estimated. Check the raw type flags before using those fields as confirmed values. Recruitment status reflects the registry record at collection, and sponsor names and conditions are labels supplied by the registry.
- First-posting year and study start year measure different events. The fixed posting windows and equal yearly quotas limit generalization. Any analysis describes this collected sample, with limited applicability to the wider registry or to clinical trials worldwide.

With the virtual environment active, run this command from the project root to regenerate the cleaned CSV from the saved raw file.

```sh
python scripts/clean_data.py
```

## MySQL setup and ingestion

| Table | Contents | Loaded rows |
| --- | --- | ---: |
| `sponsors` | One row per unique lead sponsor, with an auto-incrementing `sponsor_id`. | 2,502 |
| `trials` | One row per NCT ID, with a foreign key to its lead sponsor. | 5,000 |
| `trial_conditions` | One row per distinct trial and condition, with a composite primary key and a foreign key to `trials`. | 8,999 |

The three tables use InnoDB and `utf8mb4_0900_bin`, so names that differ in case or accents stay distinct. Phase, status, and condition name have indexes for filtering. Missing optional values are SQL `NULL`. Dates use `VARCHAR(10)` to hold `YYYY`, `YYYY-MM`, or `YYYY-MM-DD` exactly as supplied. An enrollment of `0` is stored as zero.

1. If `.env` is missing, copy `.env.example` to `.env` in the project root. Set `DB_USER` and `DB_PASSWORD` to your local MySQL credentials and keep `DB_NAME=clinisight`. Git ignores `.env`.
2. Run the schema from the project root. The command prompts for your MySQL password. Adjust the host, port, and user to match your `.env`.

   ```powershell
   mysql --host=localhost --port=3306 --user=root --password --default-character-set=utf8mb4 --execute="source database/schema.sql"
   ```

3. With the virtual environment active, run the loader. It imports the dataset in one transaction, rolls back on errors, and refuses to run when any of the three tables already has records.

   ```powershell
   python scripts/load_data.py
   ```

To check the sponsor relationship in MySQL, run this query against `clinisight`.

```sql
SELECT t.trial_id, t.title, s.sponsor_name
FROM trials AS t
JOIN sponsors AS s ON s.sponsor_id = t.sponsor_id
ORDER BY t.trial_id
LIMIT 5;
```

## SQL analytics

- **Overview** counts all studies, completed studies, and studies listed as recruiting in the snapshot. It also returns recorded enrollment and distributions by phase and status.
- **Clinical Trial Explorer** returns one row per study, with its lead sponsor and all recorded conditions. Search matches literal text in titles or conditions without case sensitivity. Phase, status, and sponsor filters can be combined. `Missing phase` is available separately from `Not Applicable`.
- **Analytics** ranks the top ten conditions and sponsors by study count, counts studies by reported start year, and compares total enrollment, average enrollment, and studies with known enrollment by phase.

Select `clinisight` in a MySQL client and run any labelled query in [database/analytics.sql](database/analytics.sql). The file demonstrates `JOIN`, `LEFT JOIN`, `EXISTS`, `GROUP BY`, `HAVING`, `UNION ALL`, and ordered `GROUP_CONCAT`. The wrapper functions in [db.py](db.py) use the same SQL. `execute_query()` returns a Pandas DataFrame, and `get_filter_options()` returns lists keyed by `phase`, `status`, and `sponsor`.

Enrollment totals and averages combine reported actual and estimated figures. Missing enrollment is excluded, and explicit zeroes are included. Start-year counts exclude missing dates and include future reported starts, such as the estimated start in 2028. The trends describe the collected sample, which uses equal first-posting-year quotas.
