import sys
import matplotlib.pyplot as plt
import ipaddress
from PySide6.QtCore import QTimer
from pathlib import Path

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QIODevice
from collections import Counter
from datetime import datetime, timedelta
from collections import defaultdict
from PySide6.QtGui import QIcon


app = QApplication(sys.argv)

BASE_DIR = Path(__file__).resolve().parent

ui_file = QFile(str(BASE_DIR / "log_window.ui"))

if not ui_file.open(QIODevice.OpenModeFlag.ReadOnly):
    print("Помилка відкриття файлу інтерфейсу!")
    sys.exit(1)

loader = QUiLoader()
window = loader.load(ui_file)
ui_file.close()

if window is None:
    print("Помилка завантаження інтерфейсу!")
    sys.exit(1)

window.setStyleSheet("""
    QMainWindow {
        background-color: #101827;
    }

    QWidget {
        color: #E5E7EB;
        font-family: Segoe UI;
        font-size: 9pt;
    }

    QLineEdit, QSpinBox, QTextEdit {
        background-color: #1E293B;
        color: #F8FAFC;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 8px;
        min-height: 30px;
    }

    QTextEdit {
        min-height: 100px;
        font-size: 10pt;
    }

    QPushButton {
        background-color: #2563EB;
        color: white;
        border: none;
        border-radius: 9px;
        padding: 5px;
        min-height: 35px;
        font-weight: bold;
        font-size: 9pt;
    }

    QPushButton:hover {
        background-color: #3B82F6;
    }

    QPushButton:pressed {
        background-color: #1D4ED8;
    }
        QMenuBar {
        background-color: #1E293B;
        color: #E5E7EB;
        padding: 4px;
        border-bottom: 1px solid #334155;
    }

    QMenuBar::item {
        background: transparent;
        padding: 6px 12px;
        border-radius: 5px;
    }

    QMenuBar::item:selected {
        background-color: #2563EB;
        color: white;
    }

    QMenu {
        background-color: #1E293B;
        color: #E5E7EB;
        border: 1px solid #334155;
        padding: 5px;
    }

    QMenu::item {
        padding: 8px 25px;
        border-radius: 5px;
    }

    QMenu::item:selected {
        background-color: #2563EB;
        color: white;
    }
""")

# Список записів журналу
events = []


# Завантаження та перевірка журналу
def load_file():
    file_path, _ = QFileDialog.getOpenFileName(
        window,
        "Виберіть журнал подій",
        str(BASE_DIR),
        "Текстові файли (*.txt);;Усі файли (*)"
    )

    if not file_path:
        return

    try:
        new_events = []

        with open(file_path, "r", encoding="utf-8-sig") as file:
            lines = file.readlines()

        for number, line in enumerate(lines, start=1):

            if not line.strip():
                continue

            parts = [part.strip() for part in line.split(";")]

            if len(parts) != 5:
                raise ValueError(
                    f"Рядок {number}: неправильна кількість полів."
                )

            date, user, ip, event_type, result = parts

            try:
                datetime.strptime(date, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                raise ValueError(
                    f"Рядок {number}: некоректна дата або час."
                )

            if not user:
                raise ValueError(
                    f"Рядок {number}: відсутній користувач."
                )

            try:
                ipaddress.ip_address(ip)
            except ValueError:
                raise ValueError(
                    f"Рядок {number}: некоректна IP-адреса."
                )

            if event_type not in (
                "LOGIN_SUCCESS",
                "LOGIN_FAILED",
                "LOGOUT",
                "PASSWORD_CHANGE"
            ):
                raise ValueError(
                    f"Рядок {number}: невідомий тип події."
                )

            if result not in ("SUCCESS", "FAILURE"):
                raise ValueError(
                    f"Рядок {number}: некоректний результат операції."
                )

            new_events.append({
                "datetime": date,
                "user": user,
                "ip": ip,
                "event": event_type,
                "result": result
            })

        if not new_events:
            raise ValueError("Файл журналу порожній!")

        events.clear()
        events.extend(new_events)

        window.filePathEdit.setText(file_path)

        window.resultsTextEdit.setPlainText(
            f"Файл успішно завантажено!\n\n"
            f"Шлях: {file_path}\n"
            f"Кількість записів: {len(events)}"
        )

    except Exception as error:
        QMessageBox.critical(window, "Помилка", str(error))


# Підключення кнопки
window.loadButton.clicked.connect(load_file)

# Перегляд усіх записів журналу
def view_events():
    if not events:
        QMessageBox.warning(
            window,
            "Увага",
            "Спочатку завантажте файл журналу!"
        )
        return

    output = "ЖУРНАЛ ПОДІЙ ІНФОРМАЦІЙНОЇ СИСТЕМИ\n"
    output += "=" * 60 + "\n"
    output += f"Загальна кількість записів: {len(events)}\n\n"

    for i, event in enumerate(events, start=1):
        output += (
            f"Запис №{i}\n"
            f"Дата і час: {event['datetime']}\n"
            f"Користувач: {event['user']}\n"
            f"IP-адреса: {event['ip']}\n"
            f"Тип події: {event['event']}\n"
            f"Результат: {event['result']}\n"
            + "-" * 60 + "\n"
        )

    window.resultsTextEdit.setPlainText(output)


# Підключення кнопки перегляду
window.viewButton.clicked.connect(view_events)

# Підрахунок невдалих входів
def failed_logins():
    if not events:
        QMessageBox.warning(
            window,
            "Увага",
            "Спочатку завантажте файл журналу!"
        )
        return

    failed = Counter(
        event["user"]
        for event in events
        if event["event"] == "LOGIN_FAILED"
    )

    output = "АНАЛІЗ НЕВДАЛИХ СПРОБ ВХОДУ\n"
    output += "=" * 60 + "\n\n"

    output += f"Загальна кількість невдалих входів: {sum(failed.values())}\n\n"

    if not failed:
        output += "Невдалих спроб входу не виявлено.\n"
    else:
        for user, count in failed.most_common():
            output += f"Користувач: {user}\n"
            output += f"Невдалих спроб: {count}\n"
            output += "-" * 60 + "\n"

    window.resultsTextEdit.setPlainText(output)


# Підключення кнопки
window.failedButton.clicked.connect(failed_logins)

# Аналіз IP-адрес
def analyze_ips():
    if not events:
        QMessageBox.warning(
            window,
            "Увага",
            "Спочатку завантажте файл журналу!"
        )
        return

    failed_ips = Counter(
        event["ip"]
        for event in events
        if event["event"] == "LOGIN_FAILED"
    )

    output = "АНАЛІЗ IP-АДРЕС\n"
    output += "=" * 60 + "\n\n"

    output += f"Кількість IP-адрес з невдалими входами: {len(failed_ips)}\n\n"

    if not failed_ips:
        output += "Невдалих спроб входу не виявлено.\n"
    else:
        for ip, count in failed_ips.most_common():
            output += f"IP-адреса: {ip}\n"
            output += f"Невдалих спроб: {count}\n"
            output += "-" * 60 + "\n"

        ip, count = failed_ips.most_common(1)[0]

        output += f"\nНайбільше невдалих входів:\n"
        output += f"IP-адреса: {ip}\n"
        output += f"Кількість спроб: {count}\n"

    window.resultsTextEdit.setPlainText(output)


# Підключення кнопки
window.ipButton.clicked.connect(analyze_ips)

# Виявлення підозрілих послідовностей
def detect_suspicious():
    threshold = window.attemptsSpinBox.value()
    minutes = window.timeSpinBox.value()

    user_attempts = defaultdict(list)
    ip_attempts = defaultdict(list)

    for event in events:
        if event["event"] == "LOGIN_FAILED":
            timestamp = datetime.strptime(
                event["datetime"],
                "%Y-%m-%d %H:%M:%S"
            )

            user_attempts[event["user"]].append(timestamp)
            ip_attempts[event["ip"]].append(timestamp)

    def find_suspicious(groups):
        suspicious = {}

        for name, timestamps in groups.items():
            timestamps.sort()

            left = 0
            maximum = 0

            for right in range(len(timestamps)):
                while timestamps[right] - timestamps[left] > timedelta(minutes=minutes):
                    left += 1

                count = right - left + 1
                maximum = max(maximum, count)

            if maximum >= threshold:
                suspicious[name] = maximum

        return suspicious

    return (
        find_suspicious(user_attempts),
        find_suspicious(ip_attempts)
    )


# Відображення підозрілої активності
def show_suspicious():
    if not events:
        QMessageBox.warning(
            window,
            "Увага",
            "Спочатку завантажте файл журналу!"
        )
        return

    try:
        users, ips = detect_suspicious()

        output = "АНАЛІЗ ПІДОЗРІЛОЇ АКТИВНОСТІ\n"
        output += "=" * 60 + "\n\n"

        output += f"Поріг невдалих спроб: {window.attemptsSpinBox.value()}\n"
        output += f"Часовий проміжок: {window.timeSpinBox.value()} хв\n\n"

        output += "ПІДОЗРІЛІ КОРИСТУВАЧІ\n"

        if users:
            for user, count in users.items():
                output += f"{user}: {count} невдалих спроб\n"
        else:
            output += "Не виявлено.\n"

        output += "\nПІДОЗРІЛІ IP-АДРЕСИ\n"

        if ips:
            for ip, count in ips.items():
                output += f"{ip}: {count} невдалих спроб\n"
        else:
            output += "Не виявлено.\n"

        output += "\n" + "=" * 60 + "\n"
        output += f"Підозрілих користувачів: {len(users)}\n"
        output += f"Підозрілих IP-адрес: {len(ips)}\n"

        window.resultsTextEdit.setPlainText(output)

    except ValueError:
        QMessageBox.critical(
            window,
            "Помилка",
            "Некоректний формат дати або часу в журналі!"
        )


# Підключення кнопки
window.suspiciousButton.clicked.connect(show_suspicious)

# Розрахунок балів ризику
def calculate_risk():
    suspicious_users, suspicious_ips = detect_suspicious()

    scores = {
        event["user"]: 0
        for event in events
    }

    for event in events:
        if event["event"] == "LOGIN_FAILED":
            scores[event["user"]] += 2

    for user in suspicious_users:
        scores[user] += 10

    return dict(
        sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )
    )


# Визначення рівня ризику
def get_risk_level(score):
    if score >= 15:
        return "ВИСОКИЙ"
    elif score >= 5:
        return "СЕРЕДНІЙ"
    else:
        return "НИЗЬКИЙ"


# Відображення рейтингу ризику
def show_risk():
    if not events:
        QMessageBox.warning(
            window,
            "Увага",
            "Спочатку завантажте файл журналу!"
        )
        return

    try:
        scores = calculate_risk()

        output = "ОЦІНЮВАННЯ РИЗИКУ КОРИСТУВАЧІВ\n"
        output += "=" * 60 + "\n\n"

        for position, (user, score) in enumerate(
            scores.items(), start=1
        ):
            output += f"Місце в рейтингу: {position}\n"
            output += f"Користувач: {user}\n"
            output += f"Бали ризику: {score}\n"
            output += f"Рівень ризику: {get_risk_level(score)}\n"
            output += "-" * 60 + "\n"

        window.resultsTextEdit.setPlainText(output)

    except ValueError:
        QMessageBox.critical(
            window,
            "Помилка",
            "Некоректний формат дати або часу!"
        )


# Підключення кнопки
window.riskButton.clicked.connect(show_risk)

# Побудова графіків
def show_charts():
    if not events:
        QMessageBox.warning(
            window,
            "Увага",
            "Спочатку завантажте файл журналу!"
        )
        return

    try:
        failed_users = Counter(
            event["user"]
            for event in events
            if event["event"] == "LOGIN_FAILED"
        )

        failed_ips = Counter(
            event["ip"]
            for event in events
            if event["event"] == "LOGIN_FAILED"
        )

        scores = calculate_risk()

        plt.style.use("dark_background")

        fig, axes = plt.subplots(1, 3, figsize=(15, 5))

        fig.patch.set_facecolor("#101827")
        fig.suptitle(
            "Аналіз журналу подій",
            fontsize=16
        )

        for ax in axes:
            ax.set_facecolor("#1E293B")

        # Графік 1: невдалі входи користувачів
        axes[0].bar(
            list(failed_users.keys()),
            list(failed_users.values()),
            color="#2563EB"
        )

        axes[0].set_title("Невдалі входи")
        axes[0].set_xlabel("Користувач")
        axes[0].set_ylabel("Кількість спроб")

        # Графік 2: аналіз IP-адрес
        axes[1].bar(
            list(failed_ips.keys()),
            list(failed_ips.values()),
            color="#3B82F6"
        )

        axes[1].set_title("Активність IP-адрес")
        axes[1].set_xlabel("IP-адреса")
        axes[1].set_ylabel("Кількість невдалих входів")
        axes[1].tick_params(axis="x", rotation=30)

        # Графік 3: рейтинг ризику
        colors = [
            "#EF4444" if score >= 15
            else "#F59E0B" if score >= 5
            else "#22C55E"
            for score in scores.values()
        ]

        axes[2].bar(
            list(scores.keys()),
            list(scores.values()),
            color=colors
        )

        axes[2].set_title("Рейтинг ризику")
        axes[2].set_xlabel("Користувач")
        axes[2].set_ylabel("Бали ризику")

        plt.tight_layout()
        plt.show()

    except Exception as error:
        QMessageBox.critical(
            window,
            "Помилка",
            str(error)
        )


# Підключення кнопки
window.chartsButton.clicked.connect(show_charts)

# Виконання повного аналізу
def full_analysis():
    if not events:
        QMessageBox.warning(
            window,
            "Увага",
            "Спочатку завантажте файл журналу!"
        )
        return

    try:
        detect_suspicious()

        sections = []

        failed_logins()
        sections.append(
            window.resultsTextEdit.toPlainText()
        )

        analyze_ips()
        sections.append(
            window.resultsTextEdit.toPlainText()
        )

        show_suspicious()
        sections.append(
            window.resultsTextEdit.toPlainText()
        )

        show_risk()
        sections.append(
            window.resultsTextEdit.toPlainText()
        )

        output = "ПОВНИЙ АНАЛІЗ ЖУРНАЛУ ПОДІЙ\n"
        output += "=" * 60 + "\n\n"

        output += f"Файл: {window.filePathEdit.text()}\n"
        output += f"Кількість записів: {len(events)}\n"
        output += f"Дата аналізу: {datetime.now():%Y-%m-%d %H:%M:%S}\n\n"

        output += "\n\n".join(sections)

        window.resultsTextEdit.setPlainText(output)

    except Exception as error:
        QMessageBox.critical(
            window,
            "Помилка",
            str(error)
        )


# Підключення кнопки
window.analyzeButton.clicked.connect(full_analysis)

# Збереження результатів аналізу
def save_report():
    report = window.resultsTextEdit.toPlainText()

    if not report.strip():
        QMessageBox.warning(
            window,
            "Увага",
            "Немає результатів для збереження!"
        )
        return

    file_path, _ = QFileDialog.getSaveFileName(
        window,
        "Зберегти звіт",
        str(BASE_DIR / "analysis_report.txt"),
        "Текстові файли (*.txt)"
    )

    if not file_path:
        return

    if not file_path.lower().endswith(".txt"):
        file_path += ".txt"

    try:
        with open(file_path, "w", encoding="utf-8") as file:
            file.write(report)

        QMessageBox.information(
            window,
            "Успішно",
            f"Звіт успішно збережено!\n\n{file_path}"
        )

    except Exception as error:
        QMessageBox.critical(
            window,
            "Помилка",
            str(error)
        )


# Підключення кнопки
window.saveButton.clicked.connect(save_report)

# Очищення поля результатів
def clear_results():
    window.resultsTextEdit.clear()


# Підключення кнопки
window.clearButton.clicked.connect(clear_results)
# Повернення до головного меню
def return_to_main_menu():
    plt.close("all")
    app.quit()


window.actionMainMenu.triggered.connect(return_to_main_menu)

# Встановлення власної іконки програми
window.setWindowIcon(QIcon(str(BASE_DIR / "icon.svg")))
window.resize(1100, 700)
window.show()


# Повідомлення головного меню про готовність завдання
def notify_launcher_ready():
    if "--ready-file" in sys.argv:
        index = sys.argv.index("--ready-file")

        if index + 1 < len(sys.argv):
            ready_path = Path(sys.argv[index + 1])
            ready_path.touch()


QTimer.singleShot(0, notify_launcher_ready)

sys.exit(app.exec())