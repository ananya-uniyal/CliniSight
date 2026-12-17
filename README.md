# CliniSight

CliniSight is a clinical trial analytics dashboard project. Its goal is to make clinical trial records easier to explore and summarize by phase, recruitment status, and time period.

## Technology stack

- Python and Pandas for data preparation
- MySQL and `mysql-connector-python` for storage and queries
- Streamlit and Plotly for the dashboard and charts
- `python-dotenv` for local configuration
- Git and GitHub for version control

## Planned dashboard features

- Filter trials by phase and recruitment status.
- Compare trial counts by phase and status.
- Visualize how trial activity changes over time.

## Development status

M0 established the project structure. M1 adds a saved registry sample and a cleaning script. MySQL ingestion, analytical queries, and the dashboard are planned for later milestones.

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
