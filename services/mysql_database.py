"""Shared MySQL connection settings for Telegram bot repositories."""

import os

import pymysql


def connect_mysql(*, dict_cursor: bool = False):
    options = {
        "host": os.getenv("MYPADI_DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("MYPADI_DB_PORT", "3306")),
        "user": os.getenv("MYPADI_DB_USER", "root"),
        "password": os.getenv("MYPADI_DB_PASSWORD", ""),
        "database": os.getenv("MYPADI_DB_NAME", "mypadi"),
        "charset": "utf8mb4",
        "connect_timeout": 10,
        "autocommit": False,
    }
    if dict_cursor:
        options["cursorclass"] = pymysql.cursors.DictCursor
    return pymysql.connect(**options)
