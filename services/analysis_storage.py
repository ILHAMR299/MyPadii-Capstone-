"""Persist Telegram analyses to the MySQL database shared with Laravel."""

import os
from datetime import datetime, timezone

import pymysql


def save_telegram_analysis(
    *,
    telegram_chat_id: int | None,
    telegram_user_id: int | None,
    telegram_username: str | None,
    telegram_first_name: str | None,
    disease_label: str,
    report_text: str,
) -> None:
    connection = pymysql.connect(
        host=os.getenv("MYPADI_DB_HOST", "127.0.0.1"),
        port=int(os.getenv("MYPADI_DB_PORT", "3306")),
        user=os.getenv("MYPADI_DB_USER", "root"),
        password=os.getenv("MYPADI_DB_PASSWORD", ""),
        database=os.getenv("MYPADI_DB_NAME", "mypadi"),
        charset="utf8mb4",
        connect_timeout=10,
        autocommit=False,
    )
    timestamp = datetime.now(timezone.utc).replace(tzinfo=None)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO telegram_analyses (
                    telegram_chat_id,
                    telegram_user_id,
                    telegram_username,
                    telegram_first_name,
                    disease_label,
                    report_text,
                    created_at,
                    updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    telegram_chat_id,
                    telegram_user_id,
                    telegram_username,
                    telegram_first_name,
                    disease_label,
                    report_text,
                    timestamp,
                    timestamp,
                ),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
