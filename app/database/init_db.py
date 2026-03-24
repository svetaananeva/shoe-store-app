from app.database.connection import get_connection


def init_db() -> None:
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.executescript(
            """
            DROP TABLE IF EXISTS order_items;
            DROP TABLE IF EXISTS orders;
            DROP TABLE IF EXISTS pickup_points;
            DROP TABLE IF EXISTS products;
            DROP TABLE IF EXISTS users;
            DROP TABLE IF EXISTS roles;
            DROP TABLE IF EXISTS categories;
            DROP TABLE IF EXISTS manufacturers;
            DROP TABLE IF EXISTS suppliers;
            DROP TABLE IF EXISTS units;
            DROP TABLE IF EXISTS order_statuses;

            CREATE TABLE roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                login TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role_id INTEGER NOT NULL,
                FOREIGN KEY (role_id) REFERENCES roles(id)
            );

            CREATE TABLE categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE manufacturers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE suppliers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE units (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category_id INTEGER NOT NULL,
                description TEXT,
                manufacturer_id INTEGER NOT NULL,
                supplier_id INTEGER NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                unit_id INTEGER NOT NULL,
                stock_quantity INTEGER NOT NULL CHECK(stock_quantity >= 0),
                discount_percent REAL NOT NULL DEFAULT 0
                    CHECK(discount_percent >= 0 AND discount_percent <= 100),
                image_path TEXT,
                FOREIGN KEY (category_id) REFERENCES categories(id),
                FOREIGN KEY (manufacturer_id) REFERENCES manufacturers(id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers(id),
                FOREIGN KEY (unit_id) REFERENCES units(id)
            );

            CREATE TABLE pickup_points (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                address TEXT NOT NULL UNIQUE
            );

            CREATE TABLE order_statuses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                external_order_number INTEGER,
                article_text TEXT NOT NULL,
                order_date TEXT NOT NULL,
                pickup_date TEXT NOT NULL,
                pickup_point_id INTEGER NOT NULL,
                client_name TEXT NOT NULL,
                pickup_code TEXT NOT NULL,
                status_id INTEGER NOT NULL,
                FOREIGN KEY (pickup_point_id) REFERENCES pickup_points(id),
                FOREIGN KEY (status_id) REFERENCES order_statuses(id)
            );

            CREATE TABLE order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_article TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY (product_article) REFERENCES products(article)
            );
            """
        )

        conn.commit()