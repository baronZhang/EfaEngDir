from __future__ import annotations

import os

import psycopg2
from dotenv import load_dotenv
from psycopg2.extensions import connection as Connection

load_dotenv()

_REQUIRED_ENV_VARS: tuple[str, ...] = (
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
)


def get_connection() -> Connection:
    values: dict[str, str | None] = {}
    missing: list[str] = []
    for key in _REQUIRED_ENV_VARS:
        val: str | None = os.getenv(key)
        if not val:
            missing.append(key)
        values[key] = val
    if missing:
        raise ValueError(
            f"Missing required database environment variables: {', '.join(missing)}"
        )

    conn: Connection = psycopg2.connect(
        host=values["DB_HOST"],
        port=values["DB_PORT"],
        dbname=values["DB_NAME"],
        user=values["DB_USER"],
        password=values["DB_PASSWORD"],
    )
    return conn


def close_connection(conn: Connection | None) -> None:
    if conn:
        conn.close()
