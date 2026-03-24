from app.database.connection import get_connection


def get_suppliers():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM suppliers ORDER BY name")
        return cursor.fetchall()


def get_categories():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM categories ORDER BY name")
        return cursor.fetchall()


def get_manufacturers():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM manufacturers ORDER BY name")
        return cursor.fetchall()


def get_units():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM units ORDER BY name")
        return cursor.fetchall()


def get_products(
    search_text: str = "",
    supplier_name: str = "Все поставщики",
    sort_order: str = "",
):
    query = """
    SELECT
        p.id,
        p.article,
        p.name,
        c.name AS category,
        c.id AS category_id,
        p.description,
        m.name AS manufacturer,
        m.id AS manufacturer_id,
        s.name AS supplier,
        s.id AS supplier_id,
        p.price,
        u.name AS unit,
        u.id AS unit_id,
        p.stock_quantity,
        p.discount_percent,
        p.image_path
    FROM products p
    JOIN categories c ON c.id = p.category_id
    JOIN manufacturers m ON m.id = p.manufacturer_id
    JOIN suppliers s ON s.id = p.supplier_id
    JOIN units u ON u.id = p.unit_id
    WHERE 1 = 1
    """

    params = []

    if search_text.strip():
        query += """
        AND (
            LOWER(p.article) LIKE ?
            OR LOWER(p.name) LIKE ?
            OR LOWER(c.name) LIKE ?
            OR LOWER(COALESCE(p.description, '')) LIKE ?
            OR LOWER(m.name) LIKE ?
            OR LOWER(s.name) LIKE ?
            OR LOWER(u.name) LIKE ?
        )
        """
        pattern = f"%{search_text.lower()}%"
        params.extend([pattern, pattern, pattern, pattern, pattern, pattern, pattern])

    if supplier_name != "Все поставщики":
        query += " AND s.name = ?"
        params.append(supplier_name)

    if sort_order == "asc":
        query += " ORDER BY p.stock_quantity ASC"
    elif sort_order == "desc":
        query += " ORDER BY p.stock_quantity DESC"
    else:
        query += " ORDER BY p.id ASC"

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()


def get_product_by_id(product_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                p.id,
                p.article,
                p.name,
                p.category_id,
                p.description,
                p.manufacturer_id,
                p.supplier_id,
                p.price,
                p.unit_id,
                p.stock_quantity,
                p.discount_percent,
                p.image_path
            FROM products p
            WHERE p.id = ?
            """,
            (product_id,),
        )
        return cursor.fetchone()


def get_next_product_id() -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM products")
        row = cursor.fetchone()
        return row["next_id"]


def add_supplier_if_missing(name: str) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO suppliers(name) VALUES (?)", (name,))
        cursor.execute("SELECT id FROM suppliers WHERE name = ?", (name,))
        row = cursor.fetchone()
        conn.commit()
        return row["id"]


def add_product(data: dict) -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO products(
                article,
                name,
                category_id,
                description,
                manufacturer_id,
                supplier_id,
                price,
                unit_id,
                stock_quantity,
                discount_percent,
                image_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["article"],
                data["name"],
                data["category_id"],
                data["description"],
                data["manufacturer_id"],
                data["supplier_id"],
                data["price"],
                data["unit_id"],
                data["stock_quantity"],
                data["discount_percent"],
                data["image_path"],
            ),
        )
        conn.commit()


def update_product(product_id: int, data: dict) -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE products
            SET article = ?,
                name = ?,
                category_id = ?,
                description = ?,
                manufacturer_id = ?,
                supplier_id = ?,
                price = ?,
                unit_id = ?,
                stock_quantity = ?,
                discount_percent = ?,
                image_path = ?
            WHERE id = ?
            """,
            (
                data["article"],
                data["name"],
                data["category_id"],
                data["description"],
                data["manufacturer_id"],
                data["supplier_id"],
                data["price"],
                data["unit_id"],
                data["stock_quantity"],
                data["discount_percent"],
                data["image_path"],
                product_id,
            ),
        )
        conn.commit()


def product_exists_in_orders(product_article: str) -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 1
            FROM order_items
            WHERE product_article = ?
            LIMIT 1
            """,
            (product_article,),
        )
        return cursor.fetchone() is not None


def delete_product(product_id: int) -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()