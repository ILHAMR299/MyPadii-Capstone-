"""Store private Ollama consultation turns by Telegram user ID."""

from services.mysql_database import connect_mysql


ALLOWED_ROLES = {"user", "assistant"}


def save_conversation_message(telegram_user_id: int, role: str, content: str) -> None:
    if role not in ALLOWED_ROLES:
        raise ValueError("Role percakapan tidak valid.")
    connection = connect_mysql()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO telegram_conversations (telegram_user_id, role, content)
                VALUES (%s, %s, %s)
                """,
                (telegram_user_id, role, content),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_recent_conversation_messages(
    telegram_user_id: int, *, limit: int = 12
) -> list[dict[str, str]]:
    safe_limit = max(2, min(int(limit), 30))
    connection = connect_mysql(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT role, content
                FROM telegram_conversations
                WHERE telegram_user_id = %s
                ORDER BY id DESC
                LIMIT %s
                """,
                (telegram_user_id, safe_limit),
            )
            return list(reversed(cursor.fetchall()))
    finally:
        connection.close()


def reset_conversation(telegram_user_id: int) -> None:
    connection = connect_mysql()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM telegram_conversations WHERE telegram_user_id = %s",
                (telegram_user_id,),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
