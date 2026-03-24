from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.config import PLACEHOLDER_IMAGE
from app.repositories.product_repository import (
    delete_product,
    get_product_by_id,
    get_products,
    get_suppliers,
    product_exists_in_orders,
)
from app.ui.dialogs import ask_question, show_error, show_info, show_warning
from app.ui.order_list_window import OrderListWindow
from app.ui.product_form_window import ProductFormWindow


class ProductCard(QFrame):
    def __init__(self, product_row, role: str, edit_callback, delete_callback):
        super().__init__()
        self.product_row = product_row
        self.role = role

        background_color = "#FFFFFF"
        if product_row["stock_quantity"] == 0:
            background_color = "#87CEEB"
        elif product_row["discount_percent"] > 15:
            background_color = "#2E8B57"

        self.setStyleSheet(
            f"""
            QFrame#card {{
                background-color: {background_color};
                border: 2px solid #000000;
            }}
            QFrame#section {{
                background-color: transparent;
                border: 2px solid #000000;
            }}
            QLabel#lineLabel {{
                border: 1px solid #000000;
                padding: 4px 6px;
                background-color: transparent;
            }}
            QLabel#plainLabel {{
                border: none;
                background-color: transparent;
            }}
            """
        )

        self.setObjectName("card")
        self.setFrameShape(QFrame.NoFrame)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(18)

        # Левая секция: фото
        image_frame = QFrame()
        image_frame.setObjectName("section")
        image_layout = QVBoxLayout()
        image_layout.setContentsMargins(18, 18, 18, 18)

        image_label = QLabel()
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setObjectName("plainLabel")
        image_label.setPixmap(self.get_pixmap(product_row["image_path"]))

        image_layout.addStretch()
        image_layout.addWidget(image_label)
        image_layout.addStretch()
        image_frame.setLayout(image_layout)

        # Центральная секция: информация
        center_frame = QFrame()
        center_frame.setObjectName("section")
        center_layout = QVBoxLayout()
        center_layout.setContentsMargins(14, 14, 14, 14)
        center_layout.setSpacing(10)

        title = QLabel(f"{product_row['category']} | {product_row['name']}")
        title.setObjectName("lineLabel")
        title.setStyleSheet(
            "font-weight: bold; font-size: 16px; border: 1px solid #000000; padding: 4px 6px;"
        )

        center_layout.addWidget(title)
        center_layout.addWidget(
            self.make_line_label(
                f"Описание товара: {product_row['description'] or ''}"
            )
        )
        center_layout.addWidget(
            self.make_line_label(f"Производитель: {product_row['manufacturer']}")
        )
        center_layout.addWidget(
            self.make_line_label(f"Поставщик: {product_row['supplier']}")
        )
        center_layout.addWidget(self.build_price_label(product_row))
        center_layout.addWidget(
            self.make_line_label(f"Единица измерения: {product_row['unit']}")
        )
        center_layout.addWidget(
            self.make_line_label(
                f"Количество на складе: {product_row['stock_quantity']}"
            )
        )
        center_layout.addWidget(
            self.make_line_label(f"Артикул: {product_row['article']}")
        )

        if role == "Admin":
            buttons_layout = QHBoxLayout()
            buttons_layout.setContentsMargins(0, 6, 0, 0)
            buttons_layout.setSpacing(12)

            edit_button = QPushButton("Редактировать")
            edit_button.setMinimumWidth(160)
            edit_button.clicked.connect(lambda: edit_callback(product_row["id"]))

            delete_button = QPushButton("Удалить")
            delete_button.setMinimumWidth(160)
            delete_button.clicked.connect(lambda: delete_callback(product_row["id"]))

            buttons_layout.addStretch()
            buttons_layout.addWidget(edit_button)
            buttons_layout.addWidget(delete_button)
            buttons_layout.addStretch()

            center_layout.addLayout(buttons_layout)

        center_frame.setLayout(center_layout)

        # Правая секция: скидка
        right_frame = QFrame()
        right_frame.setObjectName("section")
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(20, 20, 20, 20)

        discount_label = QLabel(
            f"Действующая\nскидка\n\n{product_row['discount_percent']}%"
        )
        discount_label.setAlignment(Qt.AlignCenter)
        discount_label.setObjectName("plainLabel")
        discount_label.setStyleSheet(
            "font-weight: bold; font-size: 15px; border: none;"
        )

        right_layout.addStretch()
        right_layout.addWidget(discount_label)
        right_layout.addStretch()
        right_frame.setLayout(right_layout)

        main_layout.addWidget(image_frame, 2)
        main_layout.addWidget(center_frame, 4)
        main_layout.addWidget(right_frame, 1)

        self.setLayout(main_layout)

    def make_line_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("lineLabel")
        return label

    def get_pixmap(self, image_path: str) -> QPixmap:
        if image_path and Path(image_path).exists():
            pixmap = QPixmap(image_path)
        elif PLACEHOLDER_IMAGE.exists():
            pixmap = QPixmap(str(PLACEHOLDER_IMAGE))
        else:
            pixmap = QPixmap()

        return pixmap.scaled(
            220,
            160,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )

    def build_price_label(self, product_row) -> QLabel:
        if product_row["discount_percent"] > 0:
            final_price = product_row["price"] * (
                1 - product_row["discount_percent"] / 100
            )
            label = QLabel(
                f'Цена: <span style="color:red; text-decoration: line-through;">'
                f'{product_row["price"]:.2f}</span> '
                f'<span style="color:black;">{final_price:.2f}</span>'
            )
            label.setTextFormat(Qt.RichText)
        else:
            label = QLabel(f"Цена: {product_row['price']:.2f}")

        label.setObjectName("lineLabel")
        return label


class ProductListWindow(QWidget):
    def __init__(self, role: str, full_name: str):
        super().__init__()
        self.role = role
        self.full_name = full_name
        self.login_window = None
        self.product_form_window = None
        self.order_window = None

        self.setWindowTitle("Список товаров")
        self.resize(1500, 820)

        self.user_label = QLabel(f"Пользователь: {self.full_name}")
        self.user_label.setStyleSheet("font-weight: bold;")

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по товарам")

        self.supplier_combo = QComboBox()
        self.sort_combo = QComboBox()

        self.add_product_button = QPushButton("Добавить товар")
        self.add_product_button.setVisible(self.role == "Admin")

        self.orders_button = QPushButton("Заказы")
        self.orders_button.setVisible(self.role in ("Manager", "Admin"))

        self.logout_button = QPushButton("Выйти")

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.cards_widget = QWidget()
        self.cards_layout = QVBoxLayout()
        self.cards_layout.setContentsMargins(12, 12, 12, 12)
        self.cards_layout.setSpacing(14)
        self.cards_layout.addStretch()
        self.cards_widget.setLayout(self.cards_layout)
        self.scroll_area.setWidget(self.cards_widget)

        self.setup_filters()
        self.setup_layout()
        self.connect_signals()
        self.load_products()

    def setup_filters(self) -> None:
        self.supplier_combo.addItem("Все поставщики")
        for supplier in get_suppliers():
            self.supplier_combo.addItem(supplier["name"])

        self.sort_combo.addItem("Без сортировки", "")
        self.sort_combo.addItem("Количество ↑", "asc")
        self.sort_combo.addItem("Количество ↓", "desc")

        advanced_access = self.role in ("Manager", "Admin")
        self.search_input.setVisible(advanced_access)
        self.supplier_combo.setVisible(advanced_access)
        self.sort_combo.setVisible(advanced_access)

    def setup_layout(self) -> None:
        top_layout = QHBoxLayout()
        top_layout.addWidget(self.user_label)
        top_layout.addStretch()
        top_layout.addWidget(self.add_product_button)
        top_layout.addWidget(self.orders_button)
        top_layout.addWidget(self.logout_button)

        filter_layout = QHBoxLayout()
        filter_layout.addWidget(self.search_input)
        filter_layout.addWidget(self.supplier_combo)
        filter_layout.addWidget(self.sort_combo)

        main_layout = QVBoxLayout()
        main_layout.addLayout(top_layout)
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.scroll_area)

        self.setLayout(main_layout)

    def connect_signals(self) -> None:
        self.search_input.textChanged.connect(self.load_products)
        self.supplier_combo.currentIndexChanged.connect(self.load_products)
        self.sort_combo.currentIndexChanged.connect(self.load_products)
        self.logout_button.clicked.connect(self.logout)
        self.add_product_button.clicked.connect(self.open_add_product_form)
        self.orders_button.clicked.connect(self.open_orders_window)

    def clear_cards(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def load_products(self) -> None:
        self.clear_cards()

        try:
            products = get_products(
                self.search_input.text(),
                self.supplier_combo.currentText(),
                self.sort_combo.currentData(),
            )
        except Exception as error:
            show_error(self, "Ошибка", f"Не удалось загрузить список товаров:\n{error}")
            return

        if not products:
            self.cards_layout.addWidget(QLabel("Товары не найдены."))
            self.cards_layout.addStretch()
            return

        for product in products:
            card = ProductCard(
                product,
                self.role,
                self.open_edit_product_form,
                self.delete_product,
            )
            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch()

    def open_add_product_form(self) -> None:
        if self.role != "Admin":
            return

        if self.product_form_window is not None and self.product_form_window.isVisible():
            show_warning(
                self,
                "Форма уже открыта",
                "Сейчас уже открыто окно добавления или редактирования товара. "
                "Сначала закройте его, затем откройте новое.",
            )
            self.product_form_window.activateWindow()
            self.product_form_window.raise_()
            return

        self.product_form_window = ProductFormWindow(self.load_products)
        self.product_form_window.show()

    def open_edit_product_form(self, product_id: int) -> None:
        if self.role != "Admin":
            return

        if self.product_form_window is not None and self.product_form_window.isVisible():
            show_warning(
                self,
                "Форма уже открыта",
                "Нельзя открыть несколько окон редактирования товаров одновременно.",
            )
            self.product_form_window.activateWindow()
            self.product_form_window.raise_()
            return

        self.product_form_window = ProductFormWindow(
            self.load_products,
            product_id=product_id,
        )
        self.product_form_window.show()

    def delete_product(self, product_id: int) -> None:
        product = get_product_by_id(product_id)
        if product is None:
            show_error(self, "Ошибка", "Не удалось найти выбранный товар.")
            return

        if product_exists_in_orders(product["article"]):
            show_error(
                self,
                "Удаление запрещено",
                "Этот товар присутствует в заказе, поэтому его нельзя удалить. "
                "Сначала удалите или измените связанные заказы.",
            )
            return

        if not ask_question(
            self,
            "Подтверждение удаления",
            "Удалить выбранный товар? Это действие нельзя отменить.",
        ):
            return

        try:
            delete_product(product_id)
            show_info(self, "Успех", "Товар успешно удалён.")
            self.load_products()
        except Exception as error:
            show_error(self, "Ошибка удаления", f"Не удалось удалить товар:\n{error}")

    def open_orders_window(self) -> None:
        if self.role not in ("Manager", "Admin"):
            return

        self.hide()
        self.order_window = OrderListWindow(
            role=self.role,
            full_name=self.full_name,
            back_callback=self.show_again,
        )
        self.order_window.show()

    def show_again(self) -> None:
        self.show()
        self.load_products()

    def logout(self) -> None:
        from app.ui.login_window import LoginWindow

        self.login_window = LoginWindow()
        self.login_window.show()
        self.close()