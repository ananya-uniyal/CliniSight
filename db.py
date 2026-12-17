"""Connect to MySQL and read data for the CliniSight dashboard."""

from pathlib import Path

import mysql.connector
import pandas as pd
from dotenv import dotenv_values
from mysql.connector import Error


ENV_PATH = Path(__file__).resolve().with_name(".env")
ANALYTICS_PATH = ENV_PATH.parent / "database" / "analytics.sql"


def get_connection(*, use_database=True):
    """Connect to MySQL, optionally leaving the database unselected for setup."""
    settings = dotenv_values(ENV_PATH, interpolate=False)
    if not settings:
        raise RuntimeError("Copy .env.example to .env and set your local MySQL credentials.")

    try:
        port = int(settings.get("DB_PORT") or "3306")
    except ValueError:
        raise RuntimeError("Set DB_PORT in .env to a number between 1 and 65535.") from None
    if not 1 <= port <= 65535:
        raise RuntimeError("Set DB_PORT in .env to a number between 1 and 65535.")

    database = (settings.get("DB_NAME") or "clinisight") if use_database else None
    try:
        return mysql.connector.connect(
            host=settings.get("DB_HOST") or "localhost",
            port=port,
            user=settings.get("DB_USER") or "root",
            password=settings.get("DB_PASSWORD") or "",
            database=database,
            charset="utf8mb4",
            collation="utf8mb4_0900_bin",
            connection_timeout=5,
        )
    except Error as error:
        if error.errno == 1045:
            message = "MySQL rejected the connection. Check DB_USER and DB_PASSWORD in .env."
        elif error.errno == 1049:
            message = "MySQL database is missing. Run database/schema.sql to create clinisight."
        else:
            message = f"MySQL connection failed (error {error.errno}). Check the service and .env settings."
        raise RuntimeError(message) from None


def execute_query(query, params=None):
    """Run a read-only query and return its rows and column names as a DataFrame."""
    try:
        with get_connection() as connection, connection.cursor() as cursor:
            connection.start_transaction(readonly=True)
            connection.raise_on_warnings = True
            cursor.execute(query, params)
            rows = cursor.fetchall()
            columns = cursor.column_names
    except Error as error:
        raise RuntimeError(f"MySQL query failed (error {error.errno}). {error.msg}") from None
    return pd.DataFrame.from_records(rows, columns=columns, coerce_float=True).convert_dtypes()


def _read_query(name):
    """Read one SQL statement from the file shared with the MySQL client."""
    sql = ANALYTICS_PATH.read_text(encoding="utf-8")
    _, heading, statement = sql.partition(f"-- name: {name}\n")
    if not heading:
        raise RuntimeError(f"Query '{name}' is missing from database/analytics.sql.")
    return statement.split("-- name: ", 1)[0].strip()


def get_overview_stats():
    return execute_query(_read_query("overview_statistics"))


def get_phase_distribution():
    return execute_query(_read_query("phase_distribution"))


def get_status_distribution():
    return execute_query(_read_query("status_distribution"))


def search_trials(search_term=None, *, phase=None, status=None, sponsor=None):
    """Match a title or condition substring, with optional exact filters."""
    params = {"search_term": search_term, "phase": phase, "status": status, "sponsor": sponsor}
    query = _read_query("trial_search")
    for name in params:
        query = query.replace(f"@{name}", f"%({name})s")
    return execute_query(query, params)


def get_filter_options():
    """Return the available phase, status, and sponsor values for the explorer."""
    options = execute_query(_read_query("filter_options"))
    return {
        name: options.loc[options["filter_name"] == name, "filter_value"].tolist()
        for name in ("phase", "status", "sponsor")
    }


def get_top_conditions():
    return execute_query(_read_query("top_conditions"))


def get_top_sponsors():
    return execute_query(_read_query("top_sponsors"))


def get_studies_by_start_year():
    return execute_query(_read_query("studies_by_start_year"))


def get_enrollment_by_phase():
    return execute_query(_read_query("enrollment_by_phase"))
