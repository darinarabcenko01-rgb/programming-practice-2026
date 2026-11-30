
import sys
import subprocess
import tempfile
import uuid
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
    QProgressDialog
)
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QIODevice, QTimer, Qt
from PySide6.QtGui import QIcon


# 1. Шлях до папки практичної роботи
BASE_DIR = Path(__file__).resolve().parent


# 2. Створення програми
app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)


# 3. Загальна іконка програми
app_icon = QIcon(str(BASE_DIR / "icon.svg"))
app.setWindowIcon(app_icon)


# 4. Загальне оформлення інтерфейсу
STYLE = """
    QWidget {
        background-color: #111827;
        color: #e5e7eb;
        font-family: Segoe UI;
        font-size: 10pt;
    }

    QLabel#titleLabel {
        font-size: 24pt;
        font-weight: bold;
        color: white;
    }

    QLabel#aboutTitleLabel {
        font-size: 24pt;
        font-weight: bold;
        color: white;
    }

    QLabel#authorLabel {
        font-size: 11pt;
        color: #94a3b8;
    }

    QLabel#descriptionLabel {
        font-size: 10pt;
    }

    QPushButton {
        background-color: #2563eb;
        color: white;
        border: none;
        border-radius: 10px;
        padding: 10px;
        font-size: 10pt;
        font-weight: bold;
    }

    QPushButton:hover {
        background-color: #3b82f6;
    }

    QPushButton:pressed {
        background-color: #1d4ed8;
    }

    QPushButton#exitButton {
        background-color: #1e293b;
    }

    QPushButton#exitButton:hover {
        background-color: #334155;
    }

    QMenuBar {
        background-color: #1e293b;
        color: #e5e7eb;
        padding: 4px;
        border-bottom: 1px solid #334155;
    }

    QMenuBar::item {
        background: transparent;
        padding: 6px 12px;
        border-radius: 5px;
    }

    QMenuBar::item:selected {
        background-color: #2563eb;
        color: white;
    }

    QMenu {
        background-color: #1e293b;
        color: #e5e7eb;
        border: 1px solid #334155;
        padding: 5px;
    }

    QMenu::item {
        padding: 8px 25px;
        border-radius: 5px;
    }

    QMenu::item:selected {
        background-color: #2563eb;
        color: white;
    }

    QTabWidget::pane {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 6px;
    }

    QTabBar::tab {
        background-color: #1e293b;
        color: #94a3b8;
        padding: 12px 25px;
        margin-right: 4px;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        font-weight: bold;
    }

    QTabBar::tab:selected {
        background-color: #2563eb;
        color: white;
    }

    QTabBar::tab:hover:!selected {
        background-color: #334155;
        color: white;
    }

    QTextBrowser {
        background-color: #1e293b;
        color: #e5e7eb;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 12px;
        font-size: 10pt;
    }

    QScrollBar:vertical {
        background-color: #111827;
        width: 10px;
        margin: 0px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical {
        background-color: #475569;
        min-height: 30px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical:hover {
        background-color: #64748b;
    }

    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {
        height: 0px;
    }

    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {
        background: transparent;
    }
"""

app.setStyleSheet(STYLE)


# 5. Функція завантаження UI-файлів
def load_ui(filename, parent=None):
    ui_file = QFile(str(BASE_DIR / filename))

    if not ui_file.open(QIODevice.OpenModeFlag.ReadOnly):
        QMessageBox.critical(
            parent,
            "Помилка",
            f"Не вдалося відкрити {filename}"
        )
        return None

    loader = QUiLoader()
    loaded_window = loader.load(ui_file, parent)
    ui_file.close()

    if loaded_window is None:
        QMessageBox.critical(
            parent,
            "Помилка",
            loader.errorString()
        )
        return None

    loaded_window.setWindowIcon(app_icon)

    return loaded_window


# 6. Завантаження головного меню
window = load_ui("launcher.ui")
# Відображення логотипа в головному меню
window.logoLabel.setPixmap(app_icon.pixmap(80, 80))

if window is None:
    sys.exit(1)


# 7. Запуск вибраного завдання та повернення до меню

task_process = None
loading_dialog = None
ready_file = None


def show_loading(task_number):
    global loading_dialog

    loading_dialog = QProgressDialog(window)

    loading_dialog.setWindowTitle("Завантаження завдання")

    loading_dialog.setLabelText(
        f"Виконується запуск завдання {task_number}...\n"
        "Зачекайте, будь ласка."
    )

    loading_dialog.setRange(0, 0)
    loading_dialog.setCancelButton(None)
    loading_dialog.setMinimumDuration(0)
    loading_dialog.setModal(True)
    loading_dialog.setFixedSize(420, 130)
    loading_dialog.setWindowIcon(app_icon)

    loading_dialog.setStyleSheet("""
        QProgressDialog {
            background-color: #111827;
            color: #E5E7EB;
        }

        QLabel {
            color: #E5E7EB;
            font-size: 10pt;
        }

        QProgressBar {
            background-color: #334155;
            border: none;
            border-radius: 7px;
            min-height: 14px;
        }

        QProgressBar::chunk {
            background-color: #2563EB;
            border-radius: 7px;
        }
    """)

    loading_dialog.show()


def close_loading():
    global loading_dialog

    if loading_dialog is not None:
        loading_dialog.close()
        loading_dialog.deleteLater()
        loading_dialog = None

task_timer = QTimer()
task_timer.setInterval(200)


def check_task_finished():
    global task_process, ready_file

    if task_process is None:
        return

    # Перевірка завершення процесу
    if task_process.poll() is not None:
        task_timer.stop()
        task_process = None

        close_loading()

        if ready_file is not None:
            ready_file.unlink(missing_ok=True)
            ready_file = None

        window.showNormal()
        window.raise_()
        window.activateWindow()

        return

    # Перевірка готовності вікна завдання
    if ready_file is not None and ready_file.exists():
        close_loading()

        ready_file.unlink(missing_ok=True)
        ready_file = None

        window.hide()


task_timer.timeout.connect(check_task_finished)


def launch_task(task_number):
    global task_process, ready_file

    if task_process is not None:
        return

    if getattr(sys, "frozen", False):
        dist_dir = Path(sys.executable).resolve().parent.parent
    else:
        dist_dir = BASE_DIR / "dist"

    task_dir = dist_dir / f"Task{task_number}"
    exe_path = task_dir / f"Task{task_number}.exe"

    if not exe_path.exists():
        QMessageBox.critical(
            window,
            "Помилка",
            f"Не знайдено файл Task{task_number}.exe"
        )
        return

    # Створення унікального шляху до файла готовності
    ready_file = Path(tempfile.gettempdir()) / (
        f"task_ready_{uuid.uuid4().hex}.tmp"
    )

    # Відображення індикатора завантаження
    show_loading(task_number)

    try:
        task_process = subprocess.Popen(
            [str(exe_path), "--ready-file", str(ready_file)],
            cwd=str(task_dir)
        )

        task_timer.start()

    except OSError as error:
        close_loading()
        ready_file.unlink(missing_ok=True)
        ready_file = None

        QMessageBox.critical(
            window,
            "Помилка запуску",
            str(error)
        )

# 8. Відкриття вікна «Про програму»
def show_about():
    dialog = load_ui("about.ui", window)

    if dialog is None:
        return

    dialog.closeButton.clicked.connect(dialog.accept)

    dialog.exec()
    dialog.deleteLater()


# 9. Відкриття вікна «Інструкція»
def show_help():
    dialog = load_ui("help.ui", window)

    if dialog is None:
        return

    dialog.helpTabWidget.setCurrentIndex(0)

    dialog.closeButton.clicked.connect(dialog.accept)

    dialog.exec()
    dialog.deleteLater()


# 10. Підключення основних кнопок
window.task1Button.clicked.connect(
    lambda: launch_task(1)
)

window.task2Button.clicked.connect(
    lambda: launch_task(2)
)

window.exitButton.clicked.connect(app.quit)


# 11. Підключення верхнього меню
window.actionExit.triggered.connect(app.quit)

window.actionHelp.triggered.connect(show_help)

window.actionAbout.triggered.connect(show_about)

window.destroyed.connect(app.quit)
window.setAttribute(
    __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.WidgetAttribute.WA_DeleteOnClose
)

# 12. Відображення головного меню
window.show()

sys.exit(app.exec())
