"""Convert the saved ClinicalTrials.gov export into the CliniSight dataset."""

import json
import re
from datetime import date
from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
SOURCE_COLUMNS = {
    "NCTId": "trial_id",
    "BriefTitle": "title",
    "Condition": "conditions",
    "Phase": "phase",
    "OverallStatus": "status",
    "StudyType": "study_type",
    "LeadSponsorName": "sponsor_name",
    "EnrollmentCount": "enrollment",
    "StartDate": "start_date",
    "CompletionDate": "completion_date",
}
PHASE_LABELS = {
    "EARLY_PHASE1": "Early Phase 1",
    "PHASE1": "Phase 1",
    "PHASE2": "Phase 2",
    "PHASE3": "Phase 3",
    "PHASE4": "Phase 4",
    "NA": "Not Applicable",
}
CONDITION_SEPARATOR = " | "


def read_list(value):
    """Read an API list stored as JSON in one raw CSV cell."""
    if pd.isna(value):
        return []
    return [" ".join(item.split()) for item in json.loads(value) if item.strip()]


def clean_phases(value):
    codes = sorted({phase.upper() for phase in read_list(value)})
    labels = [PHASE_LABELS.get(code, code.replace("_", " ").capitalize()) for code in codes]
    return "/".join(labels) or pd.NA


def clean_date(value):
    """Validate an ISO date at the precision supplied by the registry."""
    if pd.isna(value):
        return pd.NA
    match = re.fullmatch(r"([0-9]{4})(?:-([0-9]{2})(?:-([0-9]{2}))?)?", value)
    if not match:
        return pd.NA

    year, month, day = match.groups()
    try:
        # These defaults are for validation only. Keep the source precision.
        date(int(year), int(month or 1), int(day or 1))
    except ValueError:
        return pd.NA
    return value


def clean_trials(raw):
    trials = raw[list(SOURCE_COLUMNS)].rename(columns=SOURCE_COLUMNS)
    trials = trials.apply(lambda col: col.str.replace(r"\s+", " ", regex=True).str.strip())
    trials = trials.replace("", pd.NA)

    trials["trial_id"] = trials["trial_id"].str.upper()
    valid_id = trials["trial_id"].str.fullmatch(r"NCT[0-9]{8}", na=False)
    invalid_count = int((~valid_id).sum())
    trials = trials.loc[valid_id].copy()
    before_deduplication = len(trials)
    trials = trials.drop_duplicates(subset="trial_id")
    duplicate_count = before_deduplication - len(trials)

    trials["conditions"] = trials["conditions"].map(
        lambda value: CONDITION_SEPARATOR.join(read_list(value)) or pd.NA
    )
    trials["phase"] = trials["phase"].map(clean_phases)
    for column in ("status", "study_type"):
        trials[column] = trials[column].str.replace("_", " ", regex=False).str.capitalize()
    trials["status"] = trials["status"].replace(
        {"Active not recruiting": "Active, not recruiting", "Unknown": "Unknown status"}
    )

    enrollment = pd.to_numeric(trials["enrollment"], errors="coerce")
    valid_enrollment = enrollment.ge(0) & enrollment.lt(2**63) & enrollment.mod(1).eq(0)
    trials["enrollment"] = enrollment.where(valid_enrollment).astype("Int64")

    for column in ("start_date", "completion_date"):
        trials[column] = trials[column].map(clean_date)

    return trials, invalid_count, duplicate_count


def main():
    source = DATA_DIR / "clinical_trials_raw.csv"
    raw = pd.read_csv(source, dtype="string", keep_default_na=False)
    trials, invalid_count, duplicate_count = clean_trials(raw)
    destination = DATA_DIR / "clinical_trials.csv"
    trials.to_csv(destination, index=False, encoding="utf-8", lineterminator="\n")
    print(f"Read {len(raw):,} records and wrote {len(trials):,} to {destination}.")
    print(f"Removed {invalid_count:,} invalid IDs and {duplicate_count:,} duplicate IDs.")


if __name__ == "__main__":
    main()
