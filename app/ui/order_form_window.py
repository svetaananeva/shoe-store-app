from datetime import datetime

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.repositories.order_repository import (
    add_order,
    add_pickup_point_if_missing,
    get_order_by_id,
    get_order_statuses,
    get_pickup_points,
    update_order,
)
from app.ui.dialogs import show_error, show_info


class OrderFormWindow(QWidget):
    def __init__(self, refresh_callback, order_id: int | None = None):
        super().__init__()
        self.refresh_callback = refresh_callback
        self.order_id = order_id

        self.setWindowTitle(
            "Добавление заказа" if self.order_id is None else "Редактирование заказа"
        )
        self.resize(500, 320)

        self.article_input = QLineEdit()
        self.status_combo = QComboBox()
        self.pickup_address_input = QLineEdit()
        self.order_date_input = QLineEdit()
        self.pickup_date_input = QLineEdit()

        self.save_button = QPushButton("Сохранить")
        self.cancel_button = QPushButton("Назад")

        self.load_reference_data()
        self.setup_ui()
        self.connect_signals()
        self.fill_form()

    def load_reference_data(self) -> None:
        for row in get_order_statuses():
            self.status_combo.addItem(row["name"], row["id"])

    def setup_ui(self) -> None:
        form_layout = QFormLayout()
        form_layout.addRow("Артикул:", self.article_input)
        form_layout.addRow("Статус заказа:", self.status_combo)
        form_layout.addRow("Адрес пункта выдачи:", self.pickup_address_input)
        form_layout.addRow("Дата заказа (YYYY-MM-DD):", self.order_date_input)
        form_layout.addRow("Дата выдачи (YYYY-MM-DD):", self.pickup_date_input)

        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.cancel_button)

        main_layout = QVBoxLayout()
        main_layout.addLayout(form_layout)
        main_layout.addLayout(buttons_layout)
        self.setLayout(main_layout)

    def connect_signals(self) -> None:
        self.save_button.clicked.connect(self.save_order)
        self.cancel_button.clicked.connect(self.close)

    def fill_form(self) -> None:
        if self.order_id is None:
            self.order_date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            self.pickup_date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            return

        order = get_order_by_id(self.order_id)
        if order is None:
            show_error(self, "Ошибка", "Не удалось загрузить данные заказа.")
            self.close()
            return

        self.article_input.setText(order["article_text"])
        self.pickup_address_input.setText(order["pickup_address"])
        self.order_date_input.setText(order["order_date"])
        self.pickup_date_input.setText(order["pickup_date"])

        index = self.status_combo.findData(order["status_id"])
        if index >= 0:
            self.status_combo.setCurrentIndex(index)

    def save_order(self) -> None:
        try:
            data = self.collect_data()
        except ValueError as error:
            show_error(self, "Ошибка ввода", str(error))
            return
        except Exception as error:
            show_error(self, "Ошибка", f"Не удалось подготовить данные заказа:\n{error}")
            return

        try:
            if self.order_id is None:
                add_order(data)
                show_info(self, "Успех", "Заказ успешно добавлен.")
            else:
                update_order(self.order_id, data)
                show_info(self, "Успех", "Заказ успешно обновлён.")

            self.refresh_callback()
            self.close()
        except Exception as error:
            show_error(self, "Ошибка сохранения", f"Не удалось сохранить заказ:\n{error}")

    def collect_data(self) -> dict:
        article_text = self.article_input.text().strip()
        pickup_address = self.pickup_address_input.text().strip()
        order_date = self.order_date_input.text().strip()
        pickup_date = self.pickup_date_input.text().strip()

        if not article_text:
            raise ValueError(
                "Введите артикул заказа в формате: артикул, количество, артикул, количество."
            )
        if not pickup_address:
            raise ValueError("Введите адрес пункта выдачи.")
        if not order_date:
            raise ValueError("Введите дату заказа.")
        if not pickup_date:
            raise ValueError("Введите дату выдачи.")

        self.validate_date(order_date)
        self.validate_date(pickup_date)

        pickup_point_id = add_pickup_point_if_missing(pickup_address)

        return {
            "article_text": article_text,
            "status_id": self.status_combo.currentData(),
            "pickup_point_id": pickup_point_id,
            "order_date": order_date,
            "pickup_date": pickup_date,
        }

    def validate_date(self, value: str) -> None:
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError as error:
            raise ValueError(
                "Дата должна быть введена в формате YYYY-MM-DD."
            ) from error