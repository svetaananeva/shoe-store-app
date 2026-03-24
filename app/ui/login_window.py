from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.services.auth_service import authenticate
from app.ui.dialogs import show_error
from app.ui.product_list_window import ProductListWindow


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Авторизация")
        self.resize(420, 220)

        self.product_window = None

        self.title_label = QLabel("Вход в систему")
        self.title_label.setStyleSheet("font-size: 18px; font-weight: bold;")

        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Логин")

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Пароль")
        self.password_input.setEchoMode(QLineEdit.Password)

        self.login_button = QPushButton("Войти")
        self.guest_button = QPushButton("Войти как гость")

        self.login_button.clicked.connect(self.handle_login)
        self.guest_button.clicked.connect(self.enter_as_guest)

        layout = QVBoxLayout()
        layout.addWidget(self.title_label)
        layout.addWidget(self.login_input)
        layout.addWidget(self.password_input)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.login_button)
        button_layout.addWidget(self.guest_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def handle_login(self) -> None:
        login = self.login_input.text()
        password = self.password_input.text()

        user = authenticate(login, password)
        if user is None:
            show_error(self, "Ошибка входа", "Неверный логин или пароль.")
            return

        self.open_product_window(user["role"], user["full_name"])

    def enter_as_guest(self) -> None:
        self.open_product_window("Guest", "Гость")

    def open_product_window(self, role: str, full_name: str) -> None:
        self.product_window = ProductListWindow(role=role, full_name=full_name)
        self.product_window.show()
        self.close()