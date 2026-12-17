"""Load the cleaned clinical trial data into the CliniSight MySQL tables."""

import sys
from pathlib import Path

import pandas as pd
from mysql.connector import Error


PROJECT_DIR = Path(__file__).resolve().parents[1]
# Allow direct execution from any working directory.
if not __package__:
    sys.path.insert(0, str(PROJECT_DIR))

from db import get_connection
from scripts.clean_data import CONDITION_SEPARATOR, SOURCE_COLUMNS


def check_empty_schema(cursor):
    """Require the three transactional tables and leave existing data intact."""
    cursor.execute(
        """
        SELECT COUNT(*) FROM information_schema.tables
        WHERE table_schema = DATABASE() AND engine = 'InnoDB'
          AND table_name IN ('sponsors', 'trials', 'trial_conditions')
        """
    )
    if cursor.fetchone()[0] != 3:
        raise RuntimeError("Apply database/schema.sql and verify that all three tables use InnoDB.")

    cursor.execute(
        """
        SELECT EXISTS (SELECT 1 FROM sponsors)
            OR EXISTS (SELECT 1 FROM trials)
            OR EXISTS (SELECT 1 FROM trial_conditions)
        """
    )
    if cursor.fetchone()[0]:
        raise RuntimeError("Import stopped because the CliniSight tables already contain records.")


def load_trials(trials):
    """Import the snapshot in one transaction and return the inserted counts."""
    required = ["trial_id", "title", "status", "sponsor_name"]
    if trials.empty or trials[required].eq("").any().any():
        raise ValueError("The cleaned CSV must contain records with IDs, titles, statuses, and sponsors.")

    sponsors = sorted(trials["sponsor_name"].unique())
    trial_rows = []
    condition_rows = []

    with get_connection() as connection:
        if connection.database != "clinisight":
            raise RuntimeError("Set DB_NAME=clinisight in .env before importing.")

        # Treat MySQL conversion warnings as failures so the import can roll back.
        connection.raise_on_warnings = True
        connection.start_transaction()
        try:
            with connection.cursor() as cursor:
                check_empty_schema(cursor)
                cursor.executemany(
                    "INSERT INTO sponsors (sponsor_name) VALUES (%s)",
                    [(name,) for name in sponsors],
                )
                cursor.execute("SELECT sponsor_name, sponsor_id FROM sponsors")
                sponsor_ids = dict(cursor.fetchall())

                for row in trials.itertuples(index=False):
                    trial_rows.append((
                        row.trial_id, row.title, row.phase or None, row.status,
                        row.study_type or None, sponsor_ids[row.sponsor_name],
                        int(row.enrollment) if row.enrollment else None,
                        row.start_date or None, row.completion_date or None,
                    ))
                    conditions = {name.strip() for name in row.conditions.split(CONDITION_SEPARATOR)}
                    condition_rows.extend((row.trial_id, name) for name in sorted(conditions - {""}))

                cursor.executemany(
                    """
                    INSERT INTO trials (trial_id, title, phase, status, study_type, sponsor_id,
                                        enrollment, start_date, completion_date)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    trial_rows,
                )
                cursor.executemany(
                    "INSERT INTO trial_conditions (trial_id, condition_name) VALUES (%s, %s)",
                    condition_rows,
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise

    return len(sponsors), len(trial_rows), len(condition_rows)


def main():
    source = PROJECT_DIR / "data" / "clinical_trials.csv"
    try:
        records = pd.read_csv(
            source, usecols=list(SOURCE_COLUMNS.values()), dtype="string", keep_default_na=False
        )
        sponsors, trials, conditions = load_trials(records)
    except Error as error:
        raise SystemExit(f"MySQL import failed (error {error.errno}). {error.msg}") from None
    except (RuntimeError, OSError, ValueError) as error:
        raise SystemExit(str(error)) from None
    print(f"Imported {sponsors:,} sponsors, {trials:,} trials, and {conditions:,} trial-condition pairs.")


if __name__ == "__main__":
    main()
