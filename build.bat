@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo Building Task 1...

"Завдання 1\.venv\Scripts\python.exe" -m PyInstaller --noconfirm --onedir --windowed --name "Task1" --icon "Завдання 1\icon.ico" --add-data "Завдання 1\generator_window.ui;." --add-data "Завдання 1\icon.svg;." "Завдання 1\main.py"

if errorlevel 1 goto error

echo Building Task 2...

"Завдання 2\.venv\Scripts\python.exe" -m PyInstaller --noconfirm --onedir --windowed --name "Task2" --icon "Завдання 2\icon.ico" --add-data "Завдання 2\log_window.ui;." --add-data "Завдання 2\icon.svg;." --add-data "Завдання 2\events.txt;." --add-data "Завдання 2\events_error.txt;." "Завдання 2\main.py"

if errorlevel 1 goto error

echo Building Launcher...

"Завдання 1\.venv\Scripts\python.exe" -m PyInstaller --noconfirm --onedir --windowed --name "Launcher" --icon "icon.ico" --add-data "launcher.ui;." --add-data "help.ui;." --add-data "about.ui;." --add-data "icon.svg;." launcher.py

if errorlevel 1 goto error

echo.
echo All programs built successfully!
pause
exit /b 0

:error
echo.
echo Build failed!
pause
exit /b 1