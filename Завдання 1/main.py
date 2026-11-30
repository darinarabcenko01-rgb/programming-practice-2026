# 01. ІМПОРТ БІБЛІОТЕК

import sys
import math
import statistics
import time
from pathlib import Path
import matplotlib.pyplot as plt
from PySide6.QtGui import QIcon
from PySide6.QtCore import QTimer, Qt

from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QSpinBox,
    QPushButton,
    QTextEdit,
    QFileDialog,
    QMessageBox
)

from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import (
    QFile,
    QIODevice,
    QThread,
    Signal
)

from PySide6.QtWidgets import QProgressDialog


# 02. НАЛАШТУВАННЯ ШЛЯХІВ

BASE_DIR = Path(__file__).resolve().parent


# 03. АЛГОРИТМИ ГЕНЕРАТОРІВ

def lcg(count):
    a = 1664525
    c = 1013904223
    m = 2**32
    x = 12345

    numbers = []

    for i in range(count):
        x = (a * x + c) % m
        numbers.append(x / m)

    return numbers


def xorshift(count):
    x = 123456789
    numbers = []

    for i in range(count):
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        x &= 0xFFFFFFFF

        numbers.append(x / 2**32)

    return numbers


def additive(count):
    m = 2**32

    x = 123456789
    y = 987654321

    numbers = []

    for i in range(count):
        z = (x + y) % m

        x = y
        y = z

        numbers.append(z / m)

    return numbers


# 04. СТАТИСТИЧНИЙ АНАЛІЗ

def runs_test(numbers):
    average = statistics.mean(numbers)

    signs = []

    for number in numbers:
        if number >= average:
            signs.append(1)
        else:
            signs.append(0)

    runs = 1

    for i in range(1, len(signs)):
        if signs[i] != signs[i - 1]:
            runs += 1

    n1 = signs.count(1)
    n2 = signs.count(0)

    expected = 1 + (2 * n1 * n2) / (n1 + n2)

    if n1 == 0 or n2 == 0:
        z = 0
    else:
        variance_runs = (
            2 * n1 * n2 * (2 * n1 * n2 - n1 - n2)
            / ((n1 + n2) ** 2 * (n1 + n2 - 1))
        )

        if variance_runs > 0:
            z = (runs - expected) / math.sqrt(variance_runs)
        else:
            z = 0

    return runs, expected, z


def binary_series_stats(numbers):
    binary = [1 if number >= 0.5 else 0 for number in numbers]

    if not binary:
        return 0, 0, 0, 0, 0

    series_lengths = []
    current_length = 1

    zero_runs = 0
    one_runs = 0

    if binary[0] == 0:
        zero_runs += 1
    else:
        one_runs += 1

    for i in range(1, len(binary)):
        if binary[i] == binary[i - 1]:
            current_length += 1
        else:
            series_lengths.append(current_length)
            current_length = 1

            if binary[i] == 0:
                zero_runs += 1
            else:
                one_runs += 1

    series_lengths.append(current_length)

    total_runs = len(series_lengths)
    average_length = sum(series_lengths) / total_runs
    maximum_length = max(series_lengths)

    return (
        total_runs,
        average_length,
        maximum_length,
        zero_runs,
        one_runs
    )


def analyze_sequence(selected, count):
    if selected == "LCG":
        numbers = lcg(count)
        period = 2**32

    elif selected == "Xorshift":
        numbers = xorshift(count)
        period = 2**32 - 1

    else:
        numbers = additive(count)
        period = 3 * 2**31

    # Статистичні характеристики

    average = statistics.mean(numbers)
    variance = statistics.variance(numbers)
    std_dev = statistics.stdev(numbers)

    minimum = min(numbers)
    maximum = max(numbers)
    median = statistics.median(numbers)

    coefficient_variation = (
        (std_dev / average) * 100 if average != 0 else 0
    )

    # Перевірка серій

    runs, expected, z = runs_test(numbers)

    total_runs, avg_length, max_length, zero_runs, one_runs = (
        binary_series_stats(numbers)
    )

    if abs(z) <= 1.96:
        runs_result = "Тест пройдено: значущих відхилень не виявлено."
    else:
        runs_result = "Тест не пройдено: виявлено значуще відхилення."

    # Формування результатів

    output = (
        f"Генератор: {selected}\n"
        f"Кількість чисел: {count}\n"
        f"Період генератора: {period:,}\n\n"

        f"Статистичні характеристики:\n"
        f"Середнє значення: {average:.6f}\n"
        f"Дисперсія: {variance:.6f}\n"
        f"Стандартне відхилення: {std_dev:.6f}\n"
        f"Мінімум: {minimum:.6f}\n"
        f"Максимум: {maximum:.6f}\n"
        f"Медіана: {median:.6f}\n"
        f"Коефіцієнт варіації: {coefficient_variation:.2f}%\n\n"

        f"Перевірка серій:\n"
        f"Кількість серій: {runs}\n"
        f"Очікувана кількість серій: {expected:.2f}\n"
        f"Z-значення: {z:.4f}\n"
        f"{runs_result}\n\n"

        f"Бінарна перевірка серій:\n"
        f"Кількість серій: {total_runs}\n"
        f"Середня довжина серії: {avg_length:.2f}\n"
        f"Максимальна довжина серії: {max_length}\n"
        f"Кількість серій нулів: {zero_runs}\n"
        f"Кількість серій одиниць: {one_runs}\n\n"

        f"Згенерована послідовність:\n"
    )

    output += "\n".join(str(number) for number in numbers)

    return output, numbers


# 05. ДОСЛІДЖЕННЯ ПЕРІОДІВ

def lcg_period(a, c, m, seed):
    x = seed
    seen = {}

    while x not in seen:
        seen[x] = len(seen)
        x = (a * x + c) % m

    return len(seen) - seen[x]


def study_lcg_period():
    tests = [
        (5, 1, 16, 1),
        (5, 3, 16, 1),
        (4, 1, 16, 1),
        (5, 1, 32, 1),
        (13, 7, 32, 1)
    ]

    output = "Дослідження періоду LCG:\n\n"

    for a, c, m, seed in tests:
        period = lcg_period(a, c, m, seed)
        max_period = m

        output += (
            f"a = {a}, c = {c}, m = {m}, seed = {seed}\n"
            f"Експериментальний період: {period}\n"
            f"Максимально можливий період: {max_period}\n"
        )

        if period == max_period:
            output += "Результат: досягнуто максимального періоду.\n\n"
        else:
            output += "Результат: максимального періоду не досягнуто.\n\n"

    return output


def check_lcg_conditions(a, c, m):
    conditions = []

    condition1 = math.gcd(c, m) == 1

    conditions.append(
        ("НСД(c, m) = 1", condition1)
    )

    prime_factors = set()
    temp = m
    divisor = 2

    while divisor * divisor <= temp:
        if temp % divisor == 0:
            prime_factors.add(divisor)

            while temp % divisor == 0:
                temp //= divisor

        divisor += 1

    if temp > 1:
        prime_factors.add(temp)

    condition2 = all(
        (a - 1) % p == 0 for p in prime_factors
    )

    conditions.append(
        ("a - 1 ділиться на всі прості дільники m", condition2)
    )

    condition3 = m % 4 != 0 or (a - 1) % 4 == 0

    conditions.append(
        ("Якщо m кратне 4, то a - 1 кратне 4", condition3)
    )

    return conditions


def show_lcg_conditions():
    a = 1664525
    c = 1013904223
    m = 2**32

    conditions = check_lcg_conditions(a, c, m)

    output = "Перевірка умов теореми Гюлла — Добелла:\n\n"
    output += f"a = {a}\n"
    output += f"c = {c}\n"
    output += f"m = {m:,}\n\n"

    for description, result in conditions:
        status = "Виконано" if result else "Не виконано"
        output += f"{description}: {status}\n"

    if all(result for _, result in conditions):
        output += "\nВисновок: LCG має максимальний період.\n"
        output += f"Теоретичний період: {m:,}"
    else:
        output += "\nВисновок: максимальний період не гарантований."

    return output


def compare_generator_periods():
    generators = [
        ("LCG", lcg, 2**32),
        ("Xorshift", xorshift, 2**32 - 1),
        ("Additive", additive, 3 * 2**31)
    ]

    count = 1000
    output = "Порівняння періодів генераторів:\n\n"

    for name, generator, period in generators:
        numbers = generator(count)
        unique_count = len(set(numbers))

        output += (
            f"Генератор: {name}\n"
            f"Кількість згенерованих чисел: {count}\n"
            f"Кількість унікальних значень: {unique_count}\n"
            f"Теоретичний період: {period:,}\n"
            f"Повторення у вибірці: "
            f"{'є' if unique_count < count else 'не виявлено'}\n\n"
        )

    output += (
        "Примітка: відсутність повторень у вибірці з 1000 чисел "
        "не доводить досягнення повного теоретичного періоду."
    )

    return output


# 06. ДОСЛІДЖЕННЯ ШВИДКОДІЇ

def benchmark_generators(sizes=None):
    if sizes is None:
        sizes = [10**3, 10**4, 10**5, 10**6, 10**7]

    generators = [
        ("LCG", lcg),
        ("Xorshift", xorshift),
        ("Additive", additive)
    ]

    results_data = {}
    lines = ["Порівняння швидкості генераторів:", ""]

    for name, generator in generators:
        times = []
        lines.append(name)

        for size in sizes:
            start = time.perf_counter()

            generated_numbers = generator(size)

            elapsed = time.perf_counter() - start

            del generated_numbers

            times.append(elapsed)

            lines.append(
                f"{size} чисел: {elapsed:.6f} с"
            )

        results_data[name] = times
        lines.append("")

    return "\n".join(lines), sizes, results_data

# Окремий потік для порівняння швидкодії

class BenchmarkWorker(QThread):
    result_ready = Signal(str, object, object)
    error_occurred = Signal(str)

    def run(self):
        try:
            output, sizes, results_data = benchmark_generators()

            self.result_ready.emit(
                output, sizes, results_data
            )

        except Exception as error:
            self.error_occurred.emit(str(error))

# Окремий потік для повного аналізу

class FullAnalysisWorker(QThread):
    result_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, selected, count):
        super().__init__()

        self.selected = selected
        self.count = count

    def run(self):
        try:
            output = calculate_full_analysis(
                self.selected,
                self.count
            )

            self.result_ready.emit(output)

        except Exception as error:
            self.error_occurred.emit(str(error))

# 07. ПОБУДОВА ГРАФІКІВ

def plot_sequence(numbers, selected):
    # Діаграма розсіювання

    plt.figure(figsize=(7, 5))

    x = numbers[:-1]
    y = numbers[1:]

    plt.scatter(x, y, s=8)

    plt.title(f"Графік розсіювання — {selected}")
    plt.xlabel("Попереднє значення")
    plt.ylabel("Наступне значення")
    plt.grid(True)
    plt.tight_layout()

    # Гістограма

    plt.figure(figsize=(8, 5))

    plt.hist(numbers, bins=20, edgecolor="black")

    plt.title(f"Гістограма розподілу — {selected}")
    plt.xlabel("Значення")
    plt.ylabel("Кількість чисел")
    plt.xlim(0, 1)
    plt.grid(axis="y")
    plt.tight_layout()

    plt.show()


def plot_benchmark(sizes, results_data):
    plt.figure(figsize=(9, 5))

    for name, times in results_data.items():
        plt.plot(sizes, times, marker="o", label=name)

    plt.xscale("log")
    plt.yscale("log")

    plt.title("Порівняння швидкодії генераторів")
    plt.xlabel("Кількість згенерованих чисел")
    plt.ylabel("Час виконання (секунди)")

    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    plt.show()


# 08. КНОПКА «ГЕНЕРУВАТИ»

def generate_numbers():
    count = count_input.value()
    selected = algorithm.currentText()

    if count < 2:
        QMessageBox.warning(
            window,
            "Попередження",
            "Для статистичного аналізу потрібно щонайменше 2 числа."
        )
        return

    output, numbers = analyze_sequence(selected, count)

    results.setPlainText(output)

    plot_sequence(numbers, selected)


# 09. КНОПКА «ПОРІВНЯТИ ШВИДКІСТЬ»

def show_benchmark():
    global benchmark_worker, progress_dialog

    progress_dialog = QProgressDialog(window)

    progress_dialog.setWindowTitle("Порівняння швидкодії")
    progress_dialog.setLabelText(
        "Виконується порівняння швидкості генераторів...\n"
        "Зачекайте, будь ласка."
    )

    progress_dialog.setRange(0, 0)
    progress_dialog.setCancelButton(None)
    progress_dialog.setMinimumDuration(0)
    progress_dialog.setModal(True)
    progress_dialog.setFixedSize(420, 130)

    progress_dialog.setStyleSheet("""
        QProgressDialog {
            background-color: #101827;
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

    benchmark_button.setEnabled(False)

    benchmark_worker = BenchmarkWorker()

    benchmark_worker.result_ready.connect(benchmark_finished)
    benchmark_worker.error_occurred.connect(benchmark_error)

    progress_dialog.show()
    benchmark_worker.start()


def benchmark_finished(output, sizes, results_data):
    benchmark_worker.wait()
    progress_dialog.close()
    benchmark_button.setEnabled(True)

    results.setPlainText(output)

    plot_benchmark(sizes, results_data)


def benchmark_error(error):
    benchmark_worker.wait()
    progress_dialog.close()
    benchmark_button.setEnabled(True)

    QMessageBox.critical(window, "Помилка", error)


# 10. КНОПКА «ДОСЛІДИТИ ПЕРІОД LCG»

def show_period_study():
    output = study_lcg_period()

    results.setPlainText(output)


# 11. КНОПКА «ПОРІВНЯТИ ПЕРІОДИ»

def show_compare_periods():
    output = compare_generator_periods()

    results.setPlainText(output)


# 12. КНОПКА ПЕРЕВІРКИ ТЕОРЕМИ

def display_lcg_conditions():
    output = show_lcg_conditions()

    results.setPlainText(output)


# 13. КНОПКА «ПОВНИЙ АНАЛІЗ»

def calculate_full_analysis(selected, count):
    separator = "\n" + "=" * 60 + "\n\n"

    # Генерування та статистичний аналіз

    generated_output, _ = analyze_sequence(selected, count)

    statistics_output, _, sequence = generated_output.partition(
        "Згенерована послідовність:\n"
    )

    output = "ПОВНИЙ АНАЛІЗ ГЕНЕРАТОРІВ\n"
    output += separator

    output += f"Обраний генератор: {selected}\n"
    output += f"Кількість чисел: {count}\n"
    output += separator

    # 1. Статистичний аналіз

    output += "1. СТАТИСТИЧНИЙ АНАЛІЗ\n\n"
    output += statistics_output
    output += separator

    # 2. Порівняння періодів

    output += "2. ПОРІВНЯННЯ ПЕРІОДІВ ГЕНЕРАТОРІВ\n\n"
    output += compare_generator_periods()
    output += separator

    # 3. Дослідження періоду LCG

    output += "3. ДОСЛІДЖЕННЯ ПЕРІОДУ LCG\n\n"
    output += "Це дослідження стосується лише генератора LCG.\n\n"
    output += study_lcg_period()
    output += separator

    # 4. Перевірка теореми Гюлла — Добелла

    output += "4. ПЕРЕВІРКА УМОВ ТЕОРЕМИ ГЮЛЛА — ДОБЕЛЛА\n\n"
    output += "Ця теорема застосовується лише до генератора LCG.\n\n"
    output += show_lcg_conditions()
    output += separator

    # 5. Порівняння швидкодії

    output += "5. ПОРІВНЯННЯ ШВИДКОДІЇ ГЕНЕРАТОРІВ\n\n"

    benchmark_output, _, _ = benchmark_generators(
        sizes=[10**3, 10**4, 10**5, 10**6]
    )

    output += benchmark_output
    output += separator

    # 6. Виведення послідовності

    output += f"6. ЗГЕНЕРОВАНА ПОСЛІДОВНІСТЬ ({selected})\n\n"
    output += sequence

    return output

def full_analysis():
    global full_analysis_worker, full_analysis_dialog

    count = count_input.value()
    selected = algorithm.currentText()

    if count < 2:
        QMessageBox.warning(
            window,
            "Попередження",
            "Для аналізу потрібно щонайменше 2 числа."
        )
        return

    full_analysis_dialog = QProgressDialog(window)

    full_analysis_dialog.setWindowTitle("Повний аналіз")
    full_analysis_dialog.setLabelText(
        "Виконується повний аналіз генераторів...\n"
        "Зачекайте, будь ласка."
    )

    full_analysis_dialog.setRange(0, 0)
    full_analysis_dialog.setCancelButton(None)
    full_analysis_dialog.setMinimumDuration(0)
    full_analysis_dialog.setModal(True)
    full_analysis_dialog.setFixedSize(420, 130)

    full_analysis_dialog.setStyleSheet("""
        QProgressDialog {
            background-color: #101827;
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

    full_analysis_button.setEnabled(False)

    full_analysis_worker = FullAnalysisWorker(
        selected, count
    )

    full_analysis_worker.result_ready.connect(
        full_analysis_finished,
        Qt.ConnectionType.QueuedConnection
    )

    full_analysis_worker.error_occurred.connect(
        full_analysis_error,
        Qt.ConnectionType.QueuedConnection
    )

    full_analysis_dialog.show()
    full_analysis_worker.start()

def full_analysis_finished(output):
    full_analysis_worker.wait()

    results.setPlainText(output)

    full_analysis_dialog.close()
    full_analysis_dialog.deleteLater()

    full_analysis_button.setEnabled(True)


def full_analysis_error(error):
    full_analysis_worker.wait()

    full_analysis_dialog.close()
    full_analysis_dialog.deleteLater()

    full_analysis_button.setEnabled(True)

    QMessageBox.critical(
        window,
        "Помилка повного аналізу",
        error
    )


# 14. КНОПКА «ЗБЕРЕГТИ РЕЗУЛЬТАТИ»

def save_results():
    text = results.toPlainText()

    if not text.strip():
        QMessageBox.warning(
            window,
            "Попередження",
            "Немає результатів для збереження."
        )
        return

    file_path, _ = QFileDialog.getSaveFileName(
        window,
        "Зберегти результати",
        "results.txt",
        "Текстові файли (*.txt)"
    )

    if file_path:
        if not file_path.lower().endswith(".txt"):
            file_path += ".txt"

        try:
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(text)

            QMessageBox.information(
                window,
                "Успіх",
                "Результати успішно збережено!"
            )

        except OSError as error:
            QMessageBox.critical(
                window,
                "Помилка",
                f"Не вдалося зберегти файл:\n{error}"
            )


# 15. КНОПКА «ОЧИСТИТИ»

def clear_results():
    results.clear()


# 16. СТВОРЕННЯ ТА ОФОРМЛЕННЯ ІНТЕРФЕЙСУ

app = QApplication(sys.argv)

loader = QUiLoader()

ui_file = QFile(str(BASE_DIR / "generator_window.ui"))
ui_file.open(QIODevice.ReadOnly)

window = loader.load(ui_file)
ui_file.close()

window.setWindowIcon(QIcon(str(BASE_DIR / "icon.svg")))


# ОФОРМЛЕННЯ ГРАФІЧНОГО ІНТЕРФЕЙСУ

window.setStyleSheet("""
    QMainWindow {
        background-color: #101827;
    }

    QWidget {
        color: #E5E7EB;
        font-family: Segoe UI;
        font-size: 9pt;
    }

    QComboBox, QSpinBox, QTextEdit {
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


# ПОШУК ЕЛЕМЕНТІВ ІНТЕРФЕЙСУ

algorithm = window.findChild(
    QComboBox, "algorithmCombo"
)

count_input = window.findChild(
    QSpinBox, "countSpinBox"
)

results = window.findChild(
    QTextEdit, "resultsTextEdit"
)

generate_button = window.findChild(
    QPushButton, "generateButton"
)

benchmark_button = window.findChild(
    QPushButton, "benchmarkButton"
)

period_button = window.findChild(
    QPushButton, "periodButton"
)

compare_period_button = window.findChild(
    QPushButton, "comparePeriodButton"
)

lcg_conditions_button = window.findChild(
    QPushButton, "lcgConditionsButton"
)

full_analysis_button = window.findChild(
    QPushButton, "fullAnalysisButton"
)

save_button = window.findChild(
    QPushButton, "saveButton"
)

clear_button = window.findChild(
    QPushButton, "clearButton"
)


# 17. ПІДКЛЮЧЕННЯ КНОПОК

generate_button.clicked.connect(generate_numbers)

benchmark_button.clicked.connect(show_benchmark)

period_button.clicked.connect(show_period_study)

compare_period_button.clicked.connect(show_compare_periods)

lcg_conditions_button.clicked.connect(display_lcg_conditions)

full_analysis_button.clicked.connect(full_analysis)

save_button.clicked.connect(save_results)

clear_button.clicked.connect(clear_results)
# Повернення до головного меню
def return_to_main_menu():
    plt.close("all")
    app.quit()


window.actionMainMenu.triggered.connect(return_to_main_menu)

# 18. ЗАПУСК ПРОГРАМИ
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