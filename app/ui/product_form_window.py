import shutil
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import IMAGES_DIR, PLACEHOLDER_IMAGE
from app.repositories.product_repository import (
    add_product,
    add_supplier_if_missing,
    get_categories,
    get_manufacturers,
    get_next_product_id,
    get_product_by_id,
    get_units,
    update_product,
)
from app.ui.dialogs import show_error, show_info


class ProductFormWindow(QWidget):
    def __init__(self, refresh_callback, product_id: int | None = None):
        super().__init__()
        self.refresh_callback = refresh_callback
        self.product_id = product_id
        self.current_image_path = ""
        self.new_selected_image = ""

        self.setWindowTitle(
            "Добавление товара" if self.product_id is None else "Редактирование товара"
        )
        self.resize(650, 520)

        self.id_value = QLabel()
        self.article_input = QLineEdit()
        self.name_input = QLineEdit()
        self.category_combo = QComboBox()
        self.description_input = QLineEdit()
        self.manufacturer_combo = QComboBox()
        self.supplier_input = QLineEdit()
        self.price_input = QLineEdit()
        self.unit_combo = QComboBox()
        self.stock_input = QLineEdit()
        self.discount_input = QLineEdit()

        self.image_label = QLabel()
        self.image_label.setFixedSize(300, 200)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("border: 1px solid #444444;")

        self.select_image_button = QPushButton("Выбрать изображение")
        self.save_button = QPushButton("Сохранить")
        self.cancel_button = QPushButton("Назад")

        self.load_reference_data()
        self.setup_ui()
        self.connect_signals()
        self.fill_form()

    def load_reference_data(self) -> None:
        for row in get_categories():
            self.category_combo.addItem(row["name"], row["id"])

        for row in get_manufacturers():
            self.manufacturer_combo.addItem(row["name"], row["id"])

        for row in get_units():
            self.unit_combo.addItem(row["name"], row["id"])

    def setup_ui(self) -> None:
        form_layout = QFormLayout()
        form_layout.addRow("ID:", self.id_value)
        form_layout.addRow("Артикул:", self.article_input)
        form_layout.addRow("Наименование:", self.name_input)
        form_layout.addRow("Категория:", self.category_combo)
        form_layout.addRow("Описание:", self.description_input)
        form_layout.addRow("Производитель:", self.manufacturer_combo)
        form_layout.addRow("Поставщик:", self.supplier_input)
        form_layout.addRow("Цена:", self.price_input)
        form_layout.addRow("Единица измерения:", self.unit_combo)
        form_layout.addRow("Количество на складе:", self.stock_input)
        form_layout.addRow("Скидка (%):", self.discount_input)

        image_layout = QVBoxLayout()
        image_layout.addWidget(self.image_label)
        image_layout.addWidget(self.select_image_button)

        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.cancel_button)

        main_layout = QVBoxLayout()
        main_layout.addLayout(form_layout)
        main_layout.addLayout(image_layout)
        main_layout.addLayout(buttons_layout)

        self.setLayout(main_layout)

    def connect_signals(self) -> None:
        self.select_image_button.clicked.connect(self.select_image)
        self.save_button.clicked.connect(self.save_product)
        self.cancel_button.clicked.connect(self.close)

    def fill_form(self) -> None:
        if self.product_id is None:
            self.id_value.setText(str(get_next_product_id()))
            self.show_preview("")
            return

        product = get_product_by_id(self.product_id)
        if product is None:
            show_error(self, "Ошибка", "Не удалось загрузить данные товара.")
            self.close()
            return

        self.id_value.setText(str(product["id"]))
        self.article_input.setText(product["article"])
        self.name_input.setText(product["name"])
        self.description_input.setText(product["description"] or "")
        self.supplier_input.setText(str(product["supplier_id"]))
        self.price_input.setText(str(product["price"]))
        self.stock_input.setText(str(product["stock_quantity"]))
        self.discount_input.setText(str(product["discount_percent"]))

        self.set_combo_value(self.category_combo, product["category_id"])
        self.set_combo_value(self.manufacturer_combo, product["manufacturer_id"])
        self.set_combo_value(self.unit_combo, product["unit_id"])

        self.current_image_path = product["image_path"] or ""
        self.show_preview(self.current_image_path)

        from app.database.connection import get_connection

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM suppliers WHERE id = ?",
                (product["supplier_id"],),
            )
            row = cursor.fetchone()
            self.supplier_input.setText(row["name"] if row else "")

    def set_combo_value(self, combo: QComboBox, value: int) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def select_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбор изображения",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if not file_path:
            return

        self.new_selected_image = file_path
        self.show_preview(file_path)

    def show_preview(self, image_path: str) -> None:
        pixmap = QPixmap(image_path) if image_path and Path(image_path).exists() else QPixmap(str(PLACEHOLDER_IMAGE))
        self.image_label.setPixmap(
            pixmap.scaled(
                300,
                200,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def save_product(self) -> None:
        try:
            data = self.collect_data()
        except ValueError as error:
            show_error(self, "Ошибка ввода", str(error))
            return
        except Exception as error:
            show_error(self, "Ошибка", f"Не удалось подготовить данные товара:\n{error}")
            return

        try:
            if self.product_id is None:
                add_product(data)
                show_info(self, "Успех", "Товар успешно добавлен.")
            else:
                update_product(self.product_id, data)
                show_info(self, "Успех", "Товар успешно обновлён.")

            self.refresh_callback()
            self.close()
        except Exception as error:
            show_error(self, "Ошибка сохранения", f"Не удалось сохранить товар:\n{error}")

    def collect_data(self) -> dict:
        article = self.article_input.text().strip()
        name = self.name_input.text().strip()
        description = self.description_input.text().strip()
        supplier_name = self.supplier_input.text().strip()

        if not article:
            raise ValueError("Введите артикул товара.")
        if not name:
            raise ValueError("Введите наименование товара.")
        if not supplier_name:
            raise ValueError("Введите поставщика.")

        try:
            price = float(self.price_input.text().strip().replace(",", "."))
        except ValueError as error:
            raise ValueError("Цена должна быть числом.") from error

        try:
            stock_quantity = int(self.stock_input.text().strip())
        except ValueError as error:
            raise ValueError("Количество на складе должно быть целым числом.") from error

        try:
            discount_percent = float(self.discount_input.text().strip().replace(",", "."))
        except ValueError as error:
            raise ValueError("Скидка должна быть числом.") from error

        if price < 0:
            raise ValueError("Цена не может быть отрицательной.")
        if stock_quantity < 0:
            raise ValueError("Количество на складе не может быть отрицательным.")
        if discount_percent < 0 or discount_percent > 100:
            raise ValueError("Скидка должна быть в диапазоне от 0 до 100.")

        supplier_id = add_supplier_if_missing(supplier_name)
        image_path = self.prepare_image()

        return {
            "article": article,
            "name": name,
            "category_id": self.category_combo.currentData(),
            "description": description,
            "manufacturer_id": self.manufacturer_combo.currentData(),
            "supplier_id": supplier_id,
            "price": price,
            "unit_id": self.unit_combo.currentData(),
            "stock_quantity": stock_quantity,
            "discount_percent": discount_percent,
            "image_path": image_path,
        }

    def prepare_image(self) -> str:
        if not self.new_selected_image:
            return self.current_image_path

        IMAGES_DIR.mkdir(parents=True, exist_ok=True)

        source_path = Path(self.new_selected_image)
        extension = source_path.suffix.lower() or ".jpg"
        file_name = f"product_{datetime.now().strftime('%Y%m%d%H%M%S%f')}{extension}"
        target_path = IMAGES_DIR / file_name

        pixmap = QPixmap(str(source_path))
        if pixmap.isNull():
            raise ValueError("Не удалось открыть выбранное изображение.")

        scaled = pixmap.scaled(
            300,
            200,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        if not scaled.save(str(target_path)):
            raise ValueError("Не удалось сохранить изображение в папку приложения.")

        if self.current_image_path and Path(self.current_image_path).exists():
            try:
                if Path(self.current_image_path).parent == IMAGES_DIR:
                    Path(self.current_image_path).unlink()
            except OSError:
                pass

        return str(target_path)