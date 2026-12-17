"""Open a MySQL connection using CliniSight's local configuration."""

from pathlib import Path

import mysql.connector
from dotenv import dotenv_values
from mysql.connector import Error


ENV_PATH = Path(__file__).resolve().with_name(".env")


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
