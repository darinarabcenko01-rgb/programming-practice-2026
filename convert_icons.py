import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

app = QApplication(sys.argv)

BASE_DIR = Path(__file__).resolve().parent

folders = [
    BASE_DIR,
    BASE_DIR / "Завдання 1",
    BASE_DIR / "Завдання 2"
]

for folder in folders:
    svg_path = folder / "icon.svg"
    ico_path = folder / "icon.ico"

    icon = QIcon(str(svg_path))
    pixmap = icon.pixmap(256, 256)

    if pixmap.save(str(ico_path), "ICO"):
        print(f"Іконку створено: {ico_path}")
    else:
        print(f"Помилка конвертації: {svg_path}")