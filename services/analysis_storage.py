"""Persist and retrieve Telegram disease-analysis history from MySQL."""

from datetime import datetime, timezone

from services.mysql_database import connect_mysql


def save_telegram_analysis(
    *,
    telegram_chat_id: int | None,
    telegram_user_id: int | None,
    telegram_username: str | None,
    telegram_first_name: str | None,
    disease_label: str,
    report_text: str,
    confidence_score: float | None = None,
    status: str = "completed",
) -> None:
    connection = connect_mysql()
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
                    confidence_score,
                    status,
                    report_text,
                    created_at,
                    updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    telegram_chat_id,
                    telegram_user_id,
                    telegram_username,
                    telegram_first_name,
                    disease_label,
                    confidence_score,
                    status,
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


def get_telegram_analysis_history(
    telegram_user_id: int, *, limit: int = 5
) -> list[dict]:
    safe_limit = max(1, min(int(limit), 20))
    connection = connect_mysql(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT created_at, disease_label, confidence_score, status, report_text
                FROM telegram_analyses
                WHERE telegram_user_id = %s
                ORDER BY created_at DESC, id DESC
                LIMIT %s
                """,
                (telegram_user_id, safe_limit),
            )
            return list(cursor.fetchall())
    finally:
        connection.close()
