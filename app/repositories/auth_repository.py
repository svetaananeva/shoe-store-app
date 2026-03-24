from app.database.connection import get_connection


def get_user_by_credentials(login: str, password: str):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                users.id,
                users.full_name,
                users.login,
                roles.name AS role
            FROM users
            JOIN roles ON roles.id = users.role_id
            WHERE users.login = ? AND users.password = ?
            """,
            (login, password),
        )
        return cursor.fetchone()