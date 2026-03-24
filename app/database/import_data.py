from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

from app.config import (
    IMAGES_DIR,
    ORDERS_FILE,
    PICKUP_POINTS_FILE,
    PRODUCTS_FILE,
    USERS_FILE,
)
from app.database.connection import get_connection


ROLE_MAP = {
    "Администратор": "Admin",
    "Менеджер": "Manager",
    "Клиент": "Client",
    "Пользователь": "Client",
}


def import_all_data() -> None:
    with get_connection() as conn:
        cursor = conn.cursor()

        import_roles(cursor)
        import_units(cursor)
        import_categories_suppliers_manufacturers(cursor)
        import_users(cursor)
        import_pickup_points(cursor)
        import_order_statuses(cursor)
        import_products(cursor)
        import_orders(cursor)

        conn.commit()


def import_roles(cursor) -> None:
    roles = [("Client",), ("Manager",), ("Admin",)]
    cursor.executemany(
        "INSERT OR IGNORE INTO roles(name) VALUES (?)",
        roles,
    )


def import_units(cursor) -> None:
    units = collect_unique_values(PRODUCTS_FILE, 3)
    cursor.executemany(
        "INSERT OR IGNORE INTO units(name) VALUES (?)",
        [(unit,) for unit in units if unit],
    )


def import_categories_suppliers_manufacturers(cursor) -> None:
    categories = collect_unique_values(PRODUCTS_FILE, 7)
    suppliers = collect_unique_values(PRODUCTS_FILE, 5)
    manufacturers = collect_unique_values(PRODUCTS_FILE, 6)

    cursor.executemany(
        "INSERT OR IGNORE INTO categories(name) VALUES (?)",
        [(value,) for value in categories if value],
    )
    cursor.executemany(
        "INSERT OR IGNORE INTO suppliers(name) VALUES (?)",
        [(value,) for value in suppliers if value],
    )
    cursor.executemany(
        "INSERT OR IGNORE INTO manufacturers(name) VALUES (?)",
        [(value,) for value in manufacturers if value],
    )


def import_users(cursor) -> None:
    workbook = load_workbook(USERS_FILE, data_only=True)
    sheet = workbook.active

    for row in sheet.iter_rows(min_row=2, values_only=True):
        role_ru, full_name, login, password = row[:4]

        if not full_name or not login or not password:
            continue

        role_name = ROLE_MAP.get(str(role_ru).strip(), "Client")
        role_id = get_id_by_name(cursor, "roles", role_name)

        cursor.execute(
            """
            INSERT OR IGNORE INTO users(full_name, login, password, role_id)
            VALUES (?, ?, ?, ?)
            """,
            (full_name, login, password, role_id),
        )


def import_pickup_points(cursor) -> None:
    workbook = load_workbook(PICKUP_POINTS_FILE, data_only=True)
    sheet = workbook.active

    for row in sheet.iter_rows(min_row=1, values_only=True):
        address = row[0]
        if not address:
            continue

        cursor.execute(
            "INSERT OR IGNORE INTO pickup_points(address) VALUES (?)",
            (address,),
        )


def import_order_statuses(cursor) -> None:
    workbook = load_workbook(ORDERS_FILE, data_only=True)
    sheet = workbook.active

    unique_statuses = set()

    for row in sheet.iter_rows(min_row=2, values_only=True):
        status = row[7]
        if status:
            unique_statuses.add(str(status).strip())

    cursor.executemany(
        "INSERT OR IGNORE INTO order_statuses(name) VALUES (?)",
        [(status,) for status in sorted(unique_statuses)],
    )


def import_products(cursor) -> None:
    workbook = load_workbook(PRODUCTS_FILE, data_only=True)
    sheet = workbook.active

    for row in sheet.iter_rows(min_row=2, values_only=True):
        article = normalize_text(row[0])
        name = normalize_text(row[1])
        unit_name = normalize_text(row[2])
        price = row[3] or 0
        supplier_name = normalize_text(row[4])
        manufacturer_name = normalize_text(row[5])
        category_name = normalize_text(row[6])
        discount = row[7] or 0
        stock_quantity = row[8] or 0
        description = normalize_text(row[9])
        photo_name = normalize_text(row[10])

        if not article or not name:
            continue

        unit_id = get_id_by_name(cursor, "units", unit_name)
        supplier_id = get_id_by_name(cursor, "suppliers", supplier_name)
        manufacturer_id = get_id_by_name(cursor, "manufacturers", manufacturer_name)
        category_id = get_id_by_name(cursor, "categories", category_name)

        image_path = ""
        if photo_name:
            image_file = IMAGES_DIR / photo_name
            if image_file.exists():
                image_path = str(image_file)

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
                article,
                name,
                category_id,
                description,
                manufacturer_id,
                supplier_id,
                float(price),
                unit_id,
                int(stock_quantity),
                float(discount),
                image_path,
            ),
        )


def import_orders(cursor) -> None:
    workbook = load_workbook(ORDERS_FILE, data_only=True)
    sheet = workbook.active

    for row in sheet.iter_rows(min_row=2, values_only=True):
        external_order_number = row[0]
        article_text = normalize_text(row[1])
        order_date = format_excel_date(row[2])
        pickup_date = format_excel_date(row[3])
        pickup_point_number = row[4]
        client_name = normalize_text(row[5])
        pickup_code = str(row[6]) if row[6] is not None else ""
        status_name = normalize_text(row[7])

        if not article_text or not order_date or not pickup_date:
            continue

        pickup_point_id = int(pickup_point_number)
        status_id = get_id_by_name(cursor, "order_statuses", status_name)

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
                external_order_number,
                article_text,
                order_date,
                pickup_date,
                pickup_point_id,
                client_name,
                pickup_code,
                status_id,
            ),
        )

        order_id = cursor.lastrowid
        items = parse_order_items(article_text)

        for product_article, quantity in items:
            cursor.execute(
                """
                INSERT INTO order_items(order_id, product_article, quantity)
                VALUES (?, ?, ?)
                """,
                (order_id, product_article, quantity),
            )


def collect_unique_values(file_path: Path, column_index_1_based: int) -> list[str]:
    workbook = load_workbook(file_path, data_only=True)
    sheet = workbook.active

    result = []
    seen = set()

    for row in sheet.iter_rows(min_row=2, values_only=True):
        value = normalize_text(row[column_index_1_based - 1])
        if value and value not in seen:
            seen.add(value)
            result.append(value)

    return result


def normalize_text(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def format_excel_date(value) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    if value:
        return str(value)
    return ""


def get_id_by_name(cursor, table_name: str, name: str) -> int:
    cursor.execute(
        f"SELECT id FROM {table_name} WHERE name = ?",
        (name,),
    )
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Не найдено значение '{name}' в таблице {table_name}")
    return row["id"]


def parse_order_items(article_text: str) -> list[tuple[str, int]]:
    parts = [part.strip() for part in article_text.split(",")]
    items = []

    index = 0
    while index < len(parts) - 1:
        article = parts[index]
        quantity_raw = parts[index + 1]

        if article:
            quantity = int(quantity_raw)
            items.append((article, quantity))

        index += 2

    return items