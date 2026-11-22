"""The ONE database module of the system (NFR-M1).

All SQL in the project goes through the three helper functions below:
    query_one()  -> one row (or None)
    query_all()  -> a list of rows
    execute()    -> INSERT/UPDATE/DELETE, returns the new row id

Every query is parameterized (values are passed separately from the SQL
text), which prevents SQL injection.

Production uses MySQL. The automated tests use an SQLite file through the
same functions, so the rest of the code never knows which one is used.
"""
import sqlite3
from datetime import datetime
from typing import Any, Optional

import mysql.connector
from flask import current_app, g

# SQLite (tests only) stores dates as text; these two lines convert them to
# and from Python datetime objects so both engines return the same types.
sqlite3.register_adapter(datetime, lambda value: value.isoformat(" ", "seconds"))
sqlite3.register_converter("DATETIME", lambda raw: datetime.fromisoformat(raw.decode()))


class DatabaseError(Exception):
    """Raised when the database cannot be reached or a query fails (NFR-R3)."""


class DuplicateRecordError(DatabaseError):
    """Raised when an INSERT breaks a UNIQUE rule (e.g. same username twice)."""


def get_db():
    """Return the database connection for the current request.

    The connection is opened on first use and stored in Flask's ``g``
    object, so one request reuses one connection.
    """
    if "db" not in g:
        cfg = current_app.config
        try:
            if cfg["DB_ENGINE"] == "sqlite":
                g.db = sqlite3.connect(
                    cfg["SQLITE_PATH"], detect_types=sqlite3.PARSE_DECLTYPES
                )
                g.db.row_factory = sqlite3.Row
                g.db.execute("PRAGMA foreign_keys = ON")
            else:
                g.db = mysql.connector.connect(
                    host=cfg["DB_HOST"],
                    port=cfg["DB_PORT"],
                    user=cfg["DB_USER"],
                    password=cfg["DB_PASSWORD"],
                    database=cfg["DB_NAME"],
                    connection_timeout=5,
                )
        except (mysql.connector.Error, sqlite3.Error) as exc:
            raise DatabaseError("Could not connect to the database") from exc
    return g.db


def close_db(_error: Optional[BaseException] = None) -> None:
    """Close the connection at the end of each request (registered in __init__.py)."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _prepare(sql: str) -> str:
    """Adapt the placeholder style: MySQL uses %s, SQLite uses ?."""
    if current_app.config["DB_ENGINE"] == "sqlite":
        return sql.replace("%s", "?")
    return sql


def _cursor(db):
    """Open a cursor that returns rows as dictionaries ({"column": value})."""
    if current_app.config["DB_ENGINE"] == "sqlite":
        return db.cursor()
    return db.cursor(dictionary=True)


def query_one(sql: str, params: tuple = ()) -> Optional[dict[str, Any]]:
    """Run a SELECT and return the first row as a dict, or None if no row."""
    rows = query_all(sql, params)
    return rows[0] if rows else None


def query_all(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    """Run a SELECT and return all rows as a list of dicts."""
    db = get_db()
    cursor = _cursor(db)
    try:
        cursor.execute(_prepare(sql), params)
        return [dict(row) for row in cursor.fetchall()]
    except (mysql.connector.Error, sqlite3.Error) as exc:
        raise DatabaseError("Database query failed") from exc
    finally:
        cursor.close()


def execute(sql: str, params: tuple = ()) -> int:
    """Run an INSERT/UPDATE/DELETE, commit it, and return the new row id."""
    db = get_db()
    cursor = _cursor(db)
    try:
        cursor.execute(_prepare(sql), params)
        db.commit()
        return cursor.lastrowid
    except (mysql.connector.IntegrityError, sqlite3.IntegrityError) as exc:
        db.rollback()
        raise DuplicateRecordError("Record breaks a unique rule") from exc
    except (mysql.connector.Error, sqlite3.Error) as exc:
        db.rollback()
        raise DatabaseError("Database update failed") from exc
    finally:
        cursor.close()
