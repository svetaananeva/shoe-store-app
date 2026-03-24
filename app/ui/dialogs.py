from PySide6.QtWidgets import QMessageBox


def show_error(parent, title: str, text: str) -> None:
    QMessageBox.critical(parent, title, text)


def show_info(parent, title: str, text: str) -> None:
    QMessageBox.information(parent, title, text)


def show_warning(parent, title: str, text: str) -> None:
    QMessageBox.warning(parent, title, text)


def ask_question(parent, title: str, text: str) -> bool:
    result = QMessageBox.question(
        parent,
        title,
        text,
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No,
    )
    return result == QMessageBox.Yes