from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.repositories.order_repository import delete_order, get_orders
from app.ui.dialogs import ask_question, show_error, show_info
from app.ui.order_form_window import OrderFormWindow


class OrderCard(QFrame):
    def __init__(self, order_row, role: str, edit_callback, delete_callback):
        super().__init__()
        self.order_row = order_row
        self.role = role

        self.setObjectName("orderCard")
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet(
            """
            QFrame#orderCard {
                background-color: #FFFFFF;
                border: 2px solid #000000;
            }
            QFrame#orderSection {
                background-color: transparent;
                border: 2px solid #000000;
            }
            QLabel#orderLabel {
                border: none;
                background-color: transparent;
            }
            """
        )

        content = QHBoxLayout()
        content.setContentsMargins(18, 18, 18, 18)
        content.setSpacing(18)

        left_frame = QFrame()
        left_frame.setObjectName("orderSection")
        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(8)

        left_layout.addWidget(self.make_label(f"Артикул заказа: {order_row['article_text']}"))
        left_layout.addWidget(self.make_label(f"Статус заказа: {order_row['status_name']}"))
        left_layout.addWidget(
            self.make_label(f"Адрес пункта выдачи: {order_row['pickup_address']}")
        )
        left_layout.addWidget(self.make_label(f"Дата заказа: {order_row['order_date']}"))

        if role == "Admin":
            buttons_layout = QHBoxLayout()
            buttons_layout.setContentsMargins(0, 8, 0, 0)
            buttons_layout.setSpacing(12)

            edit_button = QPushButton("Редактировать")
            edit_button.setMinimumWidth(160)
            edit_button.clicked.connect(lambda: edit_callback(order_row["id"]))

            delete_button = QPushButton("Удалить")
            delete_button.setMinimumWidth(160)
            delete_button.clicked.connect(lambda: delete_callback(order_row["id"]))

            buttons_layout.addStretch()
            buttons_layout.addWidget(edit_button)
            buttons_layout.addWidget(delete_button)
            buttons_layout.addStretch()
            left_layout.addLayout(buttons_layout)

        left_frame.setLayout(left_layout)

        right_frame = QFrame()
        right_frame.setObjectName("orderSection")
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(20, 20, 20, 20)

        delivery_label = QLabel(f"Дата доставки\n\n{order_row['pickup_date']}")
        delivery_label.setAlignment(Qt.AlignCenter)
        delivery_label.setObjectName("orderLabel")
        delivery_label.setStyleSheet(
            "font-weight: bold; font-size: 15px; border: none;"
        )

        right_layout.addStretch()
        right_layout.addWidget(delivery_label)
        right_layout.addStretch()
        right_frame.setLayout(right_layout)

        content.addWidget(left_frame, 5)
        content.addWidget(right_frame, 1)
        self.setLayout(content)

    def make_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("orderLabel")
        return label


class OrderListWindow(QWidget):
    def __init__(self, role: str, full_name: str, back_callback):
        super().__init__()
        self.role = role
        self.full_name = full_name
        self.back_callback = back_callback
        self.order_form_window = None

        self.setWindowTitle("Список заказов")
        self.resize(1300, 760)

        self.user_label = QLabel(f"Пользователь: {self.full_name}")
        self.back_button = QPushButton("Назад")

        self.add_button = QPushButton("Добавить заказ")
        self.add_button.setVisible(self.role == "Admin")

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.cards_widget = QWidget()
        self.cards_layout = QVBoxLayout()
        self.cards_layout.setContentsMargins(12, 12, 12, 12)
        self.cards_layout.setSpacing(14)
        self.cards_layout.addStretch()
        self.cards_widget.setLayout(self.cards_layout)
        self.scroll_area.setWidget(self.cards_widget)

        self.setup_ui()
        self.connect_signals()
        self.load_orders()

    def setup_ui(self) -> None:
        top_layout = QHBoxLayout()
        top_layout.addWidget(self.user_label)
        top_layout.addStretch()
        top_layout.addWidget(self.add_button)
        top_layout.addWidget(self.back_button)

        main_layout = QVBoxLayout()
        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.scroll_area)
        self.setLayout(main_layout)

    def connect_signals(self) -> None:
        self.back_button.clicked.connect(self.handle_back)
        self.add_button.clicked.connect(self.open_add_order_form)

    def clear_cards(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def load_orders(self) -> None:
        self.clear_cards()

        try:
            orders = get_orders()
        except Exception as error:
            show_error(self, "Ошибка", f"Не удалось загрузить список заказов:\n{error}")
            return

        if not orders:
            self.cards_layout.addWidget(QLabel("Заказы не найдены."))
            self.cards_layout.addStretch()
            return

        for order in orders:
            card = OrderCard(
                order,
                self.role,
                self.open_edit_order_form,
                self.delete_order,
            )
            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch()

    def open_add_order_form(self) -> None:
        if self.order_form_window is not None and self.order_form_window.isVisible():
            self.order_form_window.activateWindow()
            self.order_form_window.raise_()
            return

        self.order_form_window = OrderFormWindow(self.load_orders)
        self.order_form_window.show()

    def open_edit_order_form(self, order_id: int) -> None:
        if self.role != "Admin":
            return

        if self.order_form_window is not None and self.order_form_window.isVisible():
            self.order_form_window.activateWindow()
            self.order_form_window.raise_()
            return

        self.order_form_window = OrderFormWindow(self.load_orders, order_id=order_id)
        self.order_form_window.show()

    def delete_order(self, order_id: int) -> None:
        if not ask_question(
            self,
            "Подтверждение удаления",
            "Удалить выбранный заказ? Это действие нельзя отменить.",
        ):
            return

        try:
            delete_order(order_id)
            show_info(self, "Успех", "Заказ успешно удалён.")
            self.load_orders()
        except Exception as error:
            show_error(self, "Ошибка удаления", f"Не удалось удалить заказ:\n{error}")

    def handle_back(self) -> None:
        self.close()
        self.back_callback()