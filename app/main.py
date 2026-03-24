import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app.config import APP_ICON
from app.database.import_data import import_all_data
from app.database.init_db import init_db
from app.ui.login_window import LoginWindow


def main() -> None:
    init_db()
    import_all_data()

    app = QApplication(sys.argv)

    app.setStyleSheet(
        """
        QWidget {
            font-family: "Times New Roman";
            background-color: #FFFFFF;
            color: #000000;
            font-size: 14px;
        }

        QPushButton {
            background-color: #00FA9A;
            padding: 6px 12px;
            border: 1px solid #444444;
        }

        QPushButton:hover {
            background-color: #7FFF00;
        }

        QLineEdit, QComboBox, QTableWidget {
            background-color: #FFFFFF;
        }

        QHeaderView::section {
            background-color: #7FFF00;
            padding: 4px;
            border: 1px solid #cccccc;
            font-weight: bold;
        }
        """
    )

    if APP_ICON.exists():
        app.setWindowIcon(QIcon(str(APP_ICON)))

    window = LoginWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()