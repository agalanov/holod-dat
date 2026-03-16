"""
Главный файл запуска приложения для обработки данных холодильников.
"""
import sys
import os

# Добавляем родительскую директорию в путь для импорта
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from holod_app.gui import run_app

if __name__ == "__main__":
    run_app()
