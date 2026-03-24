from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "shoe_store.db"

DATA_DIR = BASE_DIR / "data"
RESOURCES_DIR = BASE_DIR / "resources"
IMAGES_DIR = RESOURCES_DIR / "images"

PRODUCTS_FILE = DATA_DIR / "Tovar.xlsx"
USERS_FILE = DATA_DIR / "user_import.xlsx"
ORDERS_FILE = DATA_DIR / "Заказ_import.xlsx"
PICKUP_POINTS_FILE = DATA_DIR / "Пункты выдачи_import.xlsx"

PLACEHOLDER_IMAGE = RESOURCES_DIR / "picture.png"
APP_ICON = RESOURCES_DIR / "icon.ico"