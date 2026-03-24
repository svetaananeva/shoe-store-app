from app.database.connection import get_connection


def get_order_statuses():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM order_statuses ORDER BY name")
        return cursor.fetchall()


def get_pickup_points():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, address FROM pickup_points ORDER BY address")
        return cursor.fetchall()


def add_pickup_point_if_missing(address: str) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT OR IGNORE INTO pickup_points(address) VALUES (?)",
            (address,),
        )
        cursor.execute(
            "SELECT id FROM pickup_points WHERE address = ?",
            (address,),
        )
        row = cursor.fetchone()
        conn.commit()
        return row["id"]


def get_orders():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                o.id,
                o.article_text,
                s.name AS status_name,
                p.address AS pickup_address,
                o.order_date,
                o.pickup_date
            FROM orders o
            JOIN order_statuses s ON s.id = o.status_id
            JOIN pickup_points p ON p.id = o.pickup_point_id
            ORDER BY o.id
            """
        )
        return cursor.fetchall()


def get_order_by_id(order_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                o.id,
                o.article_text,
                o.status_id,
                o.pickup_point_id,
                p.address AS pickup_address,
                o.order_date,
                o.pickup_date
            FROM orders o
            JOIN pickup_points p ON p.id = o.pickup_point_id
            WHERE o.id = ?
            """,
            (order_id,),
        )
        return cursor.fetchone()


def add_order(data: dict) -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO orders(
                external_order_number,
                article_text,
                order_date,
                pickup_date,
                pickup_point_id,
                client_name,
                pickup_code,
                status_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                None,
                data["article_text"],
                data["order_date"],
                data["pickup_date"],
                data["pickup_point_id"],
                "Клиент",
                "0000",
                data["status_id"],
            ),
        )
        order_id = cursor.lastrowid

        for item_id in list_existing_order_item_ids(order_id):
            cursor.execute("DELETE FROM order_items WHERE id = ?", (item_id,))

        for article, quantity in parse_order_items(data["article_text"]):
            cursor.execute(
                """
                INSERT INTO order_items(order_id, product_article, quantity)
                VALUES (?, ?, ?)
                """,
                (order_id, article, quantity),
            )

        conn.commit()


def update_order(order_id: int, data: dict) -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE orders
            SET article_text = ?,
                order_date = ?,
                pickup_date = ?,
                pickup_point_id = ?,
                status_id = ?
            WHERE id = ?
            """,
            (
                data["article_text"],
                data["order_date"],
                data["pickup_date"],
                data["pickup_point_id"],
                data["status_id"],
                order_id,
            ),
        )

        cursor.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))

        for article, quantity in parse_order_items(data["article_text"]):
            cursor.execute(
                """
                INSERT INTO order_items(order_id, product_article, quantity)
                VALUES (?, ?, ?)
                """,
                (order_id, article, quantity),
            )

        conn.commit()


def delete_order(order_id: int) -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
        cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        conn.commit()


def list_existing_order_item_ids(order_id: int) -> list[int]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM order_items WHERE order_id = ?",
            (order_id,),
        )
        return [row["id"] for row in cursor.fetchall()]


def parse_order_items(article_text: str) -> list[tuple[str, int]]:
    parts = [part.strip() for part in article_text.split(",") if part.strip()]
    items = []

    index = 0
    while index < len(parts):
        article = parts[index]

        if index + 1 >= len(parts):
            raise ValueError(
                "Строка состава заказа должна содержать пары вида: "
                "артикул, количество, артикул, количество."
            )

        quantity_text = parts[index + 1]
        quantity = int(quantity_text)

        if quantity <= 0:
            raise ValueError("Количество товара в заказе должно быть больше нуля.")

        items.append((article, quantity))
        index += 2

    return items