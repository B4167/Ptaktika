import os
from contextlib import contextmanager
from typing import Iterator

import pymysql
from pymysql.connections import Connection

try:
    from .mysql_local import DB_CONFIG
except ImportError as e:
    raise RuntimeError(
        "Local DB config is missing: infrastructure/db/mysql_local.py"
    ) from e


DB_CONFIG = dict(DB_CONFIG, charset="utf8mb4")
# Integration tests use a separate restored database; production uses local config.
if os.environ.get("PTAKTIKA_DB_NAME"):
    DB_CONFIG["database"] = os.environ["PTAKTIKA_DB_NAME"]


def mysql_conn() -> Iterator[Connection]:
    conn = pymysql.connect(**DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_async_conn() -> Iterator[Connection]:
    conn = pymysql.connect(**DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()
