# ClinicalTrials.gov dataset summary

Collected December 17, 2026 from the [ClinicalTrials.gov API v2](https://clinicaltrials.gov/api/v2/studies). The [dataset documentation](../README.md#dataset) describes the selection method and field mapping.

## Records and coverage

| Measure | Value |
| --- | --- |
| Raw records | 5,000 |
| Cleaned records | 5,000 |
| Invalid or missing NCT IDs removed | 0 |
| Duplicate NCT IDs removed | 0 |
| Unique lead sponsor names | 2,502 |
| Distinct condition labels | 5,204 |
| Studies with multiple conditions | 1,843 |
| Studies with combined phases | 218 |
| Studies with explicit zero enrollment | 153 |
| Range of reported study start years | 1989 to 2028 |

## Missing values

| Cleaned column | Missing records |
| --- | --- |
| trial_id | 0 |
| title | 0 |
| conditions | 2 |
| phase | 1224 |
| status | 0 |
| study_type | 2 |
| sponsor_name | 0 |
| enrollment | 15 |
| start_date | 15 |
| completion_date | 40 |

## Study type

| Value | Records |
| --- | --- |
| Interventional | 3778 |
| Observational | 1209 |
| Expanded access | 11 |
| (Missing) | 2 |

## Phase

| Value | Records |
| --- | --- |
| Not Applicable | 2167 |
| (Missing) | 1224 |
| Phase 2 | 453 |
| Phase 1 | 359 |
| Phase 3 | 263 |
| Phase 4 | 256 |
| Phase 1/Phase 2 | 146 |
| Phase 2/Phase 3 | 72 |
| Early Phase 1 | 60 |

## Recruitment and overall status

| Value | Records |
| --- | --- |
| Completed | 2739 |
| Unknown status | 1141 |
| Recruiting | 360 |
| Terminated | 297 |
| Active, not recruiting | 191 |
| Withdrawn | 153 |
| Not yet recruiting | 63 |
| Enrolling by invitation | 32 |
| Suspended | 11 |
| No longer available | 5 |
| Approved for marketing | 4 |
| Available | 2 |
| Withheld | 2 |

## Dates and enrollment

| Field | Marked actual | Marked estimated | Type blank |
| --- | --- | --- | --- |
| Enrollment count | 3356 | 1629 | 15 |
| Start date | 3928 | 463 | 609 |
| Completion date | 3076 | 1883 | 41 |

| Date field | YYYY | YYYY-MM | YYYY-MM-DD | Missing |
| --- | --- | --- | --- | --- |
| start_date | 0 | 956 | 4029 | 15 |
| completion_date | 0 | 1135 | 3825 | 40 |

The latest recorded start year is 2028, from one estimated start date. A blank type flag can accompany a reported date.

## Five cleaned records

These records illustrate different study types, phases, statuses, and date precision across five first-posting years. An empty cell represents a missing value.

| trial_id | title | conditions | phase | status | study_type | sponsor_name | enrollment | start_date | completion_date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NCT02528578 | Modulation of Painful Perception | Healthy | Not Applicable | Completed | Interventional | Centre Hospitalier Universitaire de Saint Etienne | 74 | 2013-06 | 2015-11 |
| NCT03251924 | A Dose Escalation and Combination Immunotherapy Study to Evaluate BMS-986226 Alone or in Combination With Nivolumab or Ipilimumab in Patients With Advanced Solid Tumors | Cancer \| Tumors \| Neoplasm \| Malignancy | Phase 1/Phase 2 | Terminated | Interventional | Bristol-Myers Squibb | 80 | 2017-09-01 | 2021-12-20 |
| NCT04169958 | Suicide Risk Assessment by Digital Means | Suicide |  | Unknown status | Observational | The Chaim Sheba Medical Center | 50 | 2020-02-01 | 2020-12-30 |
| NCT04745689 | Study of AZD2811 + Durvalumab in ES-SCLC | Small-Cell Lung Cancer | Phase 2 | Active, not recruiting | Interventional | AstraZeneca | 31 | 2021-02-23 | 2026-12-01 |
| NCT05865743 | Perioperative SDD to Prevent Infectious Complications After Esophagectomy | Esophageal Cancer | Phase 3 | Recruiting | Interventional | Radboud University Medical Center | 854 | 2024-10-21 | 2028-06-30 |

## Validation

- The cleaned file has all ten expected columns. Every NCT ID is present, unique, and matches the registry format.
- Every enrollment is blank or a non-negative integer. Explicit zeroes and missing values match the raw records.
- All source conditions were preserved in order. Combined phases and the distinction between missing and not applicable were checked.
- The recorded dates passed calendar validation and retain the raw date precision.
- Two command-line runs from different working directories produced byte-identical cleaned files. A duplicate of a collected record was also removed in an in-memory check.
