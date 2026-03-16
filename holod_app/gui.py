"""
GUI приложение для обработки данных с датчиков холодильников.
"""
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QPushButton, QFileDialog, QComboBox,
    QSpinBox, QDoubleSpinBox, QCheckBox, QGroupBox, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QFrame, QScrollArea, QSplitter, QFormLayout, QLineEdit,
    QTextEdit, QRadioButton, QButtonGroup, QDateEdit, QTimeEdit,
    QProgressBar, QStatusBar, QMenu, QMenuBar, QToolBar
)
from PyQt6.QtCore import Qt, QDate, QTime, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QColor, QPalette, QBrush, QIcon, QAction

from .dat_parser import DatParser
from .models import (
    FridgeType, FridgeSchema, get_fridge_schema,
    ReportConfig, TargetValues, TimeFilter, ChannelMapping
)
from .excel_generator import ExcelReportGenerator


class SensorLabel(QLineEdit):
    """Редактируемая метка для названия датчика на схеме."""
    
    channel_changed = pyqtSignal(str, str)  # position_name, channel
    
    def __init__(self, position_name: str, parent=None):
        super().__init__(parent)
        self.position_name = position_name
        self.setPlaceholderText(position_name)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMaxLength(10)
        self.setStyleSheet("""
            QLineEdit {
                background-color: white;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px;
                font-size: 11px;
            }
            QLineEdit:focus {
                border: 1px solid #0078D7;
            }
        """)
        self.textChanged.connect(self._on_text_changed)
    
    def _on_text_changed(self, text: str):
        self.channel_changed.emit(self.position_name, text.strip())


class FridgeSchemaWidget(QWidget):
    """Виджет для отображения схемы холодильника."""
    
    channel_changed = pyqtSignal(str, str)  # position_name, channel
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.schema: Optional[FridgeSchema] = None
        self.sensor_inputs: Dict[str, SensorLabel] = {}
        self._init_ui()
    
    def _init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        
        # Фрейм для схемы
        self.schema_frame = QFrame()
        self.schema_frame.setStyleSheet("""
            QFrame {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 5px;
            }
        """)
        self.schema_layout = QGridLayout(self.schema_frame)
        
        self.layout.addWidget(self.schema_frame)
        
        # Заглушка, если схема не выбрана
        self.placeholder = QLabel("Выберите тип холодильника для отображения схемы")
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setStyleSheet("color: #888; font-size: 14px;")
        self.layout.addWidget(self.placeholder)
        
        self.schema_frame.setVisible(False)
        self.placeholder.setVisible(True)
    
    def set_schema(self, schema: FridgeSchema, existing_mapping: Optional[Dict[str, str]] = None):
        """Установить схему холодильника."""
        self.schema = schema
        self.schema_frame.setVisible(True)
        self.placeholder.setVisible(False)
        
        # Очистка старых виджетов
        while self.schema_layout.count():
            item = self.schema_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.sensor_inputs.clear()
        
        # Создание сетки для схемы
        # Определяем максимальные координаты для масштабирования
        max_x = max(p.x for p in schema.positions) if schema.positions else 400
        max_y = max(p.y for p in schema.positions) if schema.positions else 600
        
        # Создаем визуальное представление холодильника
        self._draw_fridge_outline()
        
        # Добавляем датчики
        for position in schema.positions:
            sensor_input = SensorLabel(position.name)
            sensor_input.setFixedWidth(80)
            
            if existing_mapping and position.name in existing_mapping:
                sensor_input.setText(existing_mapping[position.name])
            
            sensor_input.channel_changed.connect(self.channel_changed.emit)
            self.sensor_inputs[position.name] = sensor_input
            
            # Позиционирование на схеме (нормализация координат)
            row = int(position.y / (max_y / 10)) if max_y > 0 else 0
            col = int(position.x / (max_x / 6)) if max_x > 0 else 0
            
            self.schema_layout.addWidget(sensor_input, row, col, Qt.AlignmentFlag.AlignCenter)
            
            # Добавляем цветовую метку
            color_label = QLabel()
            color_label.setFixedSize(15, 15)
            color_label.setStyleSheet(f"background-color: {position.color}; border-radius: 3px;")
            self.schema_layout.addWidget(color_label, row, col + 1, Qt.AlignmentFlag.AlignLeft)
        
        # Добавляем разделитель для двухдверных холодильников
        if schema.fridge_type in [FridgeType.TWO_DOOR_WITH_STEP, FridgeType.TWO_DOOR_WITHOUT_STEP]:
            divider = QFrame()
            divider.setFrameShape(QFrame.Shape.HLine)
            divider.setStyleSheet("background-color: #888; min-height: 2px;")
            self.schema_layout.addWidget(divider, 5, 0, 1, 6)
    
    def _draw_fridge_outline(self):
        """Нарисовать контур холодильника."""
        # Добавляем заголовок
        title = QLabel(self.schema.fridge_type.value if self.schema else "")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.schema_layout.addWidget(title, 0, 0, 1, 6)
    
    def get_channel_mapping(self) -> Dict[str, str]:
        """Получить текущий маппинг каналов."""
        mapping = {}
        for position_name, sensor_input in self.sensor_inputs.items():
            text = sensor_input.text().strip()
            if text:
                mapping[position_name] = text
        return mapping


class ChannelTableWidget(QWidget):
    """Таблица для настройки каналов."""
    
    channels_updated = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.available_channels: List[str] = []
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Таблица
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Позиция", "Канал"])
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        
        layout.addWidget(self.table)
    
    def set_available_channels(self, channels: List[str]):
        """Установить список доступных каналов."""
        self.available_channels = [''] + sorted(channels)
    
    def set_positions(self, positions: List[str], mapping: Optional[Dict[str, str]] = None):
        """Установить позиции для настройки."""
        mapping = mapping or {}
        
        self.table.setRowCount(len(positions))
        
        for row, position in enumerate(positions):
            # Название позиции
            pos_item = QTableWidgetItem(position)
            pos_item.setFlags(pos_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 0, pos_item)
            
            # Выпадающий список каналов
            combo = QComboBox()
            combo.addItems(self.available_channels)
            
            if position in mapping and mapping[position] in self.available_channels:
                combo.setCurrentText(mapping[position])
            
            combo.currentTextChanged.connect(
                lambda text, pos=position: self._on_channel_changed(pos, text)
            )
            self.table.setCellWidget(row, 1, combo)
    
    def _on_channel_changed(self, position: str, channel: str):
        self.channels_updated.emit({position: channel})
    
    def get_mapping(self) -> Dict[str, str]:
        """Получить текущий маппинг."""
        mapping = {}
        for row in range(self.table.rowCount()):
            position = self.table.item(row, 0).text()
            combo = self.table.cellWidget(row, 1)
            if combo and combo.currentText():
                mapping[position] = combo.currentText()
        return mapping


class ExtraChannelsWidget(QWidget):
    """Виджет для настройки дополнительных каналов."""
    
    channels_updated = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.available_channels: List[str] = []
        self.extra_sensors: List[str] = []
        self.inputs: Dict[str, QComboBox] = {}
        self._init_ui()
    
    def _init_ui(self):
        layout = QFormLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QFormLayout(self.scroll_content)
        self.scroll_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        
        self.scroll.setWidget(self.scroll_content)
        layout.addWidget(self.scroll)
    
    def set_available_channels(self, channels: List[str]):
        """Установить список доступных каналов."""
        self.available_channels = [''] + sorted(channels)
        self._rebuild_inputs()
    
    def set_extra_sensors(self, sensors: List[str], mapping: Optional[Dict[str, str]] = None):
        """Установить список дополнительных датчиков."""
        self.extra_sensors = sensors
        mapping = mapping or {}
        
        # Сохраняем текущие значения
        current_mapping = self.get_mapping()
        current_mapping.update(mapping)
        
        self._rebuild_inputs(current_mapping)
    
    def _rebuild_inputs(self, mapping: Optional[Dict[str, str]] = None):
        """Перестроить поля ввода."""
        mapping = mapping or {}
        
        # Очистка
        while self.scroll_layout.count():
            item = self.scroll_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.inputs.clear()
        
        # Создание полей
        for sensor in self.extra_sensors:
            combo = QComboBox()
            combo.addItems(self.available_channels)
            
            if sensor in mapping and mapping[sensor] in self.available_channels:
                combo.setCurrentText(mapping[sensor])
            
            combo.currentTextChanged.connect(
                lambda text, s=sensor: self._on_channel_changed(s, text)
            )
            
            self.inputs[sensor] = combo
            self.scroll_layout.addRow(sensor, combo)
    
    def _on_channel_changed(self, sensor: str, channel: str):
        self.channels_updated.emit({sensor: channel})
    
    def get_mapping(self) -> Dict[str, str]:
        """Получить текущий маппинг."""
        mapping = {}
        for sensor, combo in self.inputs.items():
            if combo.currentText():
                mapping[sensor] = combo.currentText()
        return mapping


class TimeFilterWidget(QWidget):
    """Виджет для фильтрации по времени."""
    
    filter_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        
        # Группа кнопок для выбора режима
        self.mode_group = QButtonGroup(self)
        
        mode_layout = QHBoxLayout()
        
        self.radio_full = QRadioButton("Все данные")
        self.radio_full.setChecked(True)
        self.mode_group.addButton(self.radio_full, 0)
        mode_layout.addWidget(self.radio_full)
        
        self.radio_from_start = QRadioButton("С начала (сек)")
        self.mode_group.addButton(self.radio_from_start, 1)
        mode_layout.addWidget(self.radio_from_start)
        
        self.radio_from_end = QRadioButton("С конца (сек)")
        self.mode_group.addButton(self.radio_from_end, 2)
        mode_layout.addWidget(self.radio_from_end)
        
        self.radio_between = QRadioButton("Между датами")
        self.mode_group.addButton(self.radio_between, 3)
        mode_layout.addWidget(self.radio_between)
        
        layout.addLayout(mode_layout)
        
        # Поля для ввода секунд
        self.seconds_widget = QWidget()
        seconds_layout = QHBoxLayout(self.seconds_widget)
        seconds_layout.setContentsMargins(0, 0, 0, 0)
        
        self.spin_start = QSpinBox()
        self.spin_start.setRange(0, 9999999)
        self.spin_start.setSuffix(" сек")
        self.spin_start.setEnabled(False)
        seconds_layout.addWidget(QLabel("От:"))
        seconds_layout.addWidget(self.spin_start)
        
        self.spin_end = QSpinBox()
        self.spin_end.setRange(0, 9999999)
        self.spin_end.setSuffix(" сек")
        self.spin_end.setEnabled(False)
        seconds_layout.addWidget(QLabel("До:"))
        seconds_layout.addWidget(self.spin_end)
        
        layout.addWidget(self.seconds_widget)
        
        # Поля для ввода дат
        self.datetime_widget = QWidget()
        datetime_layout = QGridLayout(self.datetime_widget)
        datetime_layout.setContentsMargins(0, 0, 0, 0)
        
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setEnabled(False)
        self.time_start = QTimeEdit()
        self.time_start.setEnabled(False)
        
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setEnabled(False)
        self.time_end = QTimeEdit()
        self.time_end.setEnabled(False)
        
        datetime_layout.addWidget(QLabel("С:"), 0, 0)
        datetime_layout.addWidget(self.date_start, 0, 1)
        datetime_layout.addWidget(self.time_start, 0, 2)
        datetime_layout.addWidget(QLabel("По:"), 1, 0)
        datetime_layout.addWidget(self.date_end, 1, 1)
        datetime_layout.addWidget(self.time_end, 1, 2)
        
        layout.addWidget(self.datetime_widget)
        self.datetime_widget.setVisible(False)
        
        # Подключение сигналов
        self.radio_full.toggled.connect(self._on_mode_changed)
        self.radio_from_start.toggled.connect(self._on_mode_changed)
        self.radio_from_end.toggled.connect(self._on_mode_changed)
        self.radio_between.toggled.connect(self._on_mode_changed)
        
        self.spin_start.valueChanged.connect(self.filter_changed.emit)
        self.spin_end.valueChanged.connect(self.filter_changed.emit)
        self.date_start.dateChanged.connect(self.filter_changed.emit)
        self.time_start.timeChanged.connect(self.filter_changed.emit)
        self.date_end.dateChanged.connect(self.filter_changed.emit)
        self.time_end.timeChanged.connect(self.filter_changed.emit)
    
    def _on_mode_changed(self):
        """Обработка изменения режима фильтрации."""
        mode = self.mode_group.checkedId()
        
        if mode == 0:  # Все данные
            self.seconds_widget.setVisible(False)
            self.datetime_widget.setVisible(False)
        elif mode in [1, 2]:  # С начала/конца
            self.seconds_widget.setVisible(True)
            self.datetime_widget.setVisible(False)
            if mode == 1:
                self.spin_start.setEnabled(True)
                self.spin_end.setEnabled(False)
            else:
                self.spin_start.setEnabled(False)
                self.spin_end.setEnabled(True)
        else:  # Между датами
            self.seconds_widget.setVisible(False)
            self.datetime_widget.setVisible(True)
        
        self.filter_changed.emit()
    
    def set_data_range(self, start: datetime, end: datetime):
        """Установить диапазон данных для фильтрации."""
        self.date_start.setDate(QDate(start.year, start.month, start.day))
        self.time_start.setTime(QTime(start.hour, start.minute, start.second))
        self.date_end.setDate(QDate(end.year, end.month, end.day))
        self.time_end.setTime(QTime(end.hour, end.minute, end.second))
        
        # Установить максимальное значение для секунд
        total_seconds = int((end - start).total_seconds())
        self.spin_start.setMaximum(total_seconds)
        self.spin_end.setMaximum(total_seconds)
    
    def get_time_filter(self) -> TimeFilter:
        """Получить настройки фильтра."""
        mode = self.mode_group.checkedId()
        
        if mode == 0:
            return TimeFilter(mode="full")
        elif mode == 1:
            return TimeFilter(
                mode="from_start",
                start_seconds=float(self.spin_start.value())
            )
        elif mode == 2:
            return TimeFilter(
                mode="from_end",
                end_seconds=float(self.spin_end.value())
            )
        else:
            start_dt = datetime(
                self.date_start.date().year(),
                self.date_start.date().month(),
                self.date_start.date().day(),
                self.time_start.time().hour(),
                self.time_start.time().minute(),
                self.time_start.time().second()
            )
            end_dt = datetime(
                self.date_end.date().year(),
                self.date_end.date().month(),
                self.date_end.date().day(),
                self.time_end.time().hour(),
                self.time_end.time().minute(),
                self.time_end.time().second()
            )
            return TimeFilter(
                mode="between",
                start_datetime=start_dt.strftime('%Y-%m-%d %H:%M:%S'),
                end_datetime=end_dt.strftime('%Y-%m-%d %H:%M:%S')
            )


class TargetValuesWidget(QWidget):
    """Виджет для выбора целевых значений."""
    
    targets_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        
        # Чекбоксы для выбора критериев
        self.check_temp = QCheckBox("Достижение целевой температуры")
        self.check_humidity = QCheckBox("Достижение целевой влажности")
        self.check_power = QCheckBox("Уменьшение мощности")
        self.check_current = QCheckBox("Достижение целевого тока")
        
        layout.addWidget(self.check_temp)
        layout.addWidget(self.check_humidity)
        layout.addWidget(self.check_power)
        layout.addWidget(self.check_current)
        
        # Поля для ввода значений
        values_widget = QWidget()
        values_layout = QFormLayout(values_widget)
        values_layout.setContentsMargins(20, 0, 0, 0)
        
        self.spin_temp = QDoubleSpinBox()
        self.spin_temp.setRange(-50, 50)
        self.spin_temp.setSuffix(" °C")
        self.spin_temp.setDecimals(2)
        self.spin_temp.setEnabled(False)
        
        self.spin_humidity = QDoubleSpinBox()
        self.spin_humidity.setRange(0, 100)
        self.spin_humidity.setSuffix(" %")
        self.spin_humidity.setDecimals(2)
        self.spin_humidity.setEnabled(False)
        
        self.spin_power = QDoubleSpinBox()
        self.spin_power.setRange(-1000, 1000)
        self.spin_power.setSuffix(" Вт")
        self.spin_power.setDecimals(2)
        self.spin_power.setEnabled(False)
        
        self.spin_current = QDoubleSpinBox()
        self.spin_current.setRange(0, 100)
        self.spin_current.setSuffix(" А")
        self.spin_current.setDecimals(2)
        self.spin_current.setEnabled(False)
        
        values_layout.addRow("Целевая температура:", self.spin_temp)
        values_layout.addRow("Целевая влажность:", self.spin_humidity)
        values_layout.addRow("Мин. мощность:", self.spin_power)
        values_layout.addRow("Целевой ток:", self.spin_current)
        
        layout.addWidget(values_widget)
        
        # Подключение сигналов
        self.check_temp.toggled.connect(self._on_checkbox_changed)
        self.check_humidity.toggled.connect(self._on_checkbox_changed)
        self.check_power.toggled.connect(self._on_checkbox_changed)
        self.check_current.toggled.connect(self._on_checkbox_changed)
        
        self.spin_temp.valueChanged.connect(self.targets_changed.emit)
        self.spin_humidity.valueChanged.connect(self.targets_changed.emit)
        self.spin_power.valueChanged.connect(self.targets_changed.emit)
        self.spin_current.valueChanged.connect(self.targets_changed.emit)
    
    def _on_checkbox_changed(self):
        self.spin_temp.setEnabled(self.check_temp.isChecked())
        self.spin_humidity.setEnabled(self.check_humidity.isChecked())
        self.spin_power.setEnabled(self.check_power.isChecked())
        self.spin_current.setEnabled(self.check_current.isChecked())
        self.targets_changed.emit()
    
    def get_target_values(self) -> TargetValues:
        """Получить целевые значения."""
        return TargetValues(
            check_temperature=self.check_temp.isChecked(),
            target_temperature=self.spin_temp.value() if self.check_temp.isChecked() else None,
            check_humidity=self.check_humidity.isChecked(),
            target_humidity=self.spin_humidity.value() if self.check_humidity.isChecked() else None,
            check_power_decrease=self.check_power.isChecked(),
            min_power=self.spin_power.value() if self.check_power.isChecked() else None,
            check_current=self.check_current.isChecked(),
            target_current=self.spin_current.value() if self.check_current.isChecked() else None
        )


class MainWindow(QMainWindow):
    """Главное окно приложения."""
    
    def __init__(self):
        super().__init__()
        
        self.dat_parser = DatParser()
        self.data: Optional[pd.DataFrame] = None
        self.filtered_data: Optional[pd.DataFrame] = None
        self.current_schema: Optional[FridgeSchema] = None
        self.config = ReportConfig(fridge_type=FridgeType.ONE_DOOR_WITH_STEP)
        
        self._init_ui()
        self._create_menu()
    
    def _init_ui(self):
        self.setWindowTitle("Обработка данных холодильников v1.0")
        self.setMinimumSize(1200, 800)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        
        # Разделитель
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Левая панель - настройки
        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)
        
        # Правая панель - схема и предпросмотр
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)
        
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        
        main_layout.addWidget(splitter)
        
        # Статус бар
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("Готов к работе")
    
    def _create_left_panel(self) -> QWidget:
        """Создать левую панель с настройками."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Вкладки
        tabs = QTabWidget()
        
        # Вкладка 1: Файл и тип холодильника
        tab1 = self._create_file_tab()
        tabs.addTab(tab1, "Файл и тип")
        
        # Вкладка 2: Каналы
        tab2 = self._create_channels_tab()
        tabs.addTab(tab2, "Каналы")
        
        # Вкладка 3: Фильтр времени
        tab3 = self._create_time_filter_tab()
        tabs.addTab(tab3, "Фильтр времени")
        
        # Вкладка 4: Целевые значения
        tab4 = self._create_targets_tab()
        tabs.addTab(tab4, "Целевые значения")
        
        # Вкладка 5: Информация об испытании
        tab5 = self._create_info_tab()
        tabs.addTab(tab5, "Информация")
        
        layout.addWidget(tabs)
        
        # Кнопка генерации отчета
        self.btn_generate = QPushButton("📊 Сформировать отчет в Excel")
        self.btn_generate.setMinimumHeight(50)
        self.btn_generate.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.btn_generate.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.btn_generate.clicked.connect(self._generate_report)
        self.btn_generate.setEnabled(False)
        layout.addWidget(self.btn_generate)
        
        return panel
    
    def _create_file_tab(self) -> QWidget:
        """Вкладка выбора файла и типа холодильника."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Выбор файла
        file_group = QGroupBox("Загрузка файла данных")
        file_layout = QHBoxLayout(file_group)
        
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("Выберите .dat файл...")
        self.file_path_edit.setReadOnly(True)
        file_layout.addWidget(self.file_path_edit)
        
        btn_browse = QPushButton("Обзор...")
        btn_browse.clicked.connect(self._browse_file)
        file_layout.addWidget(btn_browse)
        
        layout.addWidget(file_group)
        
        # Выбор типа холодильника
        fridge_group = QGroupBox("Тип холодильника")
        fridge_layout = QVBoxLayout(fridge_group)
        
        self.fridge_combo = QComboBox()
        for fridge_type in FridgeType:
            self.fridge_combo.addItem(fridge_type.value, fridge_type)
        self.fridge_combo.currentIndexChanged.connect(self._on_fridge_type_changed)
        fridge_layout.addWidget(self.fridge_combo)
        
        layout.addWidget(fridge_group)
        
        # Информация о файле
        self.file_info_label = QLabel("")
        self.file_info_label.setStyleSheet("color: #666;")
        layout.addWidget(self.file_info_label)
        
        layout.addStretch()
        
        return tab
    
    def _create_channels_tab(self) -> QWidget:
        """Вкладка настройки каналов."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Схема холодильника
        schema_group = QGroupBox("Схема холодильника")
        schema_layout = QVBoxLayout(schema_group)
        
        self.schema_widget = FridgeSchemaWidget()
        self.schema_widget.channel_changed.connect(self._on_channel_changed)
        schema_layout.addWidget(self.schema_widget)
        
        layout.addWidget(schema_group)
        
        # Таблица каналов (альтернативный ввод)
        table_group = QGroupBox("Таблица каналов")
        table_layout = QVBoxLayout(table_group)
        
        self.channel_table = ChannelTableWidget()
        self.channel_table.channels_updated.connect(self._on_table_channels_updated)
        table_layout.addWidget(self.channel_table)
        
        layout.addWidget(table_group)
        
        # Дополнительные каналы
        extra_group = QGroupBox("Дополнительные датчики")
        extra_layout = QVBoxLayout(extra_group)
        
        self.extra_channels_widget = ExtraChannelsWidget()
        self.extra_channels_widget.channels_updated.connect(self._on_extra_channels_updated)
        extra_layout.addWidget(self.extra_channels_widget)
        
        layout.addWidget(extra_group)
        
        return tab
    
    def _create_time_filter_tab(self) -> QWidget:
        """Вкладка фильтрации по времени."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        filter_group = QGroupBox("Фильтрация по времени")
        filter_layout = QVBoxLayout(filter_group)
        
        self.time_filter_widget = TimeFilterWidget()
        self.time_filter_widget.filter_changed.connect(self._apply_time_filter)
        filter_layout.addWidget(self.time_filter_widget)
        
        layout.addWidget(filter_group)
        
        # Информация о текущем фильтре
        self.filter_info_label = QLabel("")
        self.filter_info_label.setStyleSheet("color: #666;")
        layout.addWidget(self.filter_info_label)
        
        layout.addStretch()
        
        return tab
    
    def _create_targets_tab(self) -> QWidget:
        """Вкладка целевых значений."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        targets_group = QGroupBox("Целевые значения для анализа")
        targets_layout = QVBoxLayout(targets_group)
        
        self.targets_widget = TargetValuesWidget()
        self.targets_widget.targets_changed.connect(self._on_targets_changed)
        targets_layout.addWidget(self.targets_widget)
        
        layout.addWidget(targets_group)
        
        # Подсказка
        hint_label = QLabel(
            "💡 Выберите критерии для выделения строк в отчете.\n"
            "Строки, где достигнуты целевые значения, будут выделены желтым цветом."
        )
        hint_label.setStyleSheet("color: #666; font-style: italic;")
        hint_label.setWordWrap(True)
        layout.addWidget(hint_label)
        
        layout.addStretch()
        
        return tab
    
    def _create_info_tab(self) -> QWidget:
        """Вкладка информации об испытании."""
        tab = QWidget()
        layout = QFormLayout(tab)
        
        self.edit_test_name = QLineEdit()
        self.edit_test_name.setPlaceholderText("Например: Испытание холодильника ABC-123")
        layout.addRow("Название испытания:", self.edit_test_name)
        
        self.edit_lab_tech = QLineEdit()
        self.edit_lab_tech.setPlaceholderText("ФИО лаборанта")
        layout.addRow("ФИО лаборанта:", self.edit_lab_tech)
        
        self.edit_notes = QTextEdit()
        self.edit_notes.setMaximumHeight(150)
        self.edit_notes.setPlaceholderText("Дополнительные заметки...")
        layout.addRow("Заметки:", self.edit_notes)
        
        return tab
    
    def _create_right_panel(self) -> QWidget:
        """Создать правую панель с предпросмотром."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Предпросмотр данных
        preview_group = QGroupBox("Предпросмотр данных")
        preview_layout = QVBoxLayout(preview_group)
        
        self.data_preview = QTableWidget()
        preview_layout.addWidget(self.data_preview)
        
        layout.addWidget(preview_group)
        
        return panel
    
    def _create_menu(self):
        """Создать меню приложения."""
        menubar = self.menuBar()
        
        # Файл
        file_menu = menubar.addMenu("Файл")
        
        open_action = QAction("Открыть файл...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._browse_file)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        export_action = QAction("Экспорт в Excel", self)
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self._generate_report)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Выход", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Справка
        help_menu = menubar.addMenu("Справка")
        
        about_action = QAction("О программе...", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _browse_file(self):
        """Открыть диалог выбора файла."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите файл данных",
            "",
            "DAT файлы (*.dat);;Все файлы (*.*)"
        )
        
        if file_path:
            self.file_path_edit.setText(file_path)
            self._load_file(file_path)
    
    def _load_file(self, file_path: str):
        """Загрузить и обработать файл."""
        try:
            self.statusBar.showMessage(f"Загрузка файла: {file_path}...")
            QApplication.processEvents()
            
            self.data = self.dat_parser.parse_file(file_path)
            
            # Обновление доступных каналов
            channels = self.dat_parser.get_channels()
            self.channel_table.set_available_channels(channels)
            self.extra_channels_widget.set_available_channels(channels)
            
            # Обновление информации
            self.file_info_label.setText(
                f"Загружено строк: {len(self.data)}\n"
                f"Каналов: {len(channels)}"
            )
            
            # Применение текущего фильтра времени
            self._apply_time_filter()
            
            # Обновление предпросмотра
            self._update_preview()
            
            # Активация кнопки генерации
            self.btn_generate.setEnabled(True)
            
            self.statusBar.showMessage(f"Файл загружен: {len(self.data)} записей")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить файл:\n{str(e)}")
            self.statusBar.showMessage("Ошибка загрузки файла")
    
    def _on_fridge_type_changed(self, index: int):
        """Обработка изменения типа холодильника."""
        fridge_type = self.fridge_combo.itemData(index)
        self.config.fridge_type = fridge_type
        
        # Получение схемы
        self.current_schema = get_fridge_schema(fridge_type)
        
        # Обновление виджета схемы
        existing_mapping = self.config.channel_mapping
        self.schema_widget.set_schema(self.current_schema, existing_mapping)
        
        # Обновление таблицы каналов
        positions = [p.name for p in self.current_schema.positions]
        self.channel_table.set_positions(positions, existing_mapping)
        
        # Обновление дополнительных каналов
        self.extra_channels_widget.set_extra_sensors(
            self.current_schema.extra_sensors,
            self.config.extra_channels
        )
    
    def _on_channel_changed(self, position_name: str, channel: str):
        """Обработка изменения канала на схеме."""
        if channel:
            self.config.channel_mapping[position_name] = channel
        elif position_name in self.config.channel_mapping:
            del self.config.channel_mapping[position_name]
    
    def _on_table_channels_updated(self, mapping: Dict[str, str]):
        """Обработка обновления каналов из таблицы."""
        self.config.channel_mapping.update(mapping)
    
    def _on_extra_channels_updated(self, mapping: Dict[str, str]):
        """Обработка обновления дополнительных каналов."""
        self.config.extra_channels.update(mapping)
    
    def _apply_time_filter(self):
        """Применить фильтр по времени."""
        if self.data is None:
            return
        
        time_filter = self.time_filter_widget.get_time_filter()
        self.config.time_filter = time_filter
        
        try:
            if time_filter.mode == "full":
                self.filtered_data = self.data.copy()
            elif time_filter.mode == "from_start":
                self.filtered_data = self.dat_parser.filter_by_time(
                    start_seconds=time_filter.start_seconds
                )
            elif time_filter.mode == "from_end":
                # Фильтрация с конца
                total_seconds = (self.data['Время'].max() - self.data['Время'].min()).total_seconds()
                start_seconds = total_seconds - time_filter.end_seconds
                self.filtered_data = self.dat_parser.filter_by_time(
                    start_seconds=max(0, start_seconds)
                )
            elif time_filter.mode == "between":
                if time_filter.start_datetime and time_filter.end_datetime:
                    start = datetime.strptime(time_filter.start_datetime, '%Y-%m-%d %H:%M:%S')
                    end = datetime.strptime(time_filter.end_datetime, '%Y-%m-%d %H:%M:%S')
                    self.filtered_data = self.dat_parser.filter_by_time(start=start, end=end)
                else:
                    self.filtered_data = self.data.copy()
            
            # Добавление времени от начала
            self.filtered_data = self.dat_parser.add_elapsed_time(self.filtered_data)
            
            # Обновление информации
            self.filter_info_label.setText(
                f"Отфильтровано записей: {len(self.filtered_data)}"
            )
            
            # Обновление предпросмотра
            self._update_preview()
            
        except Exception as e:
            self.filter_info_label.setText(f"Ошибка фильтрации: {str(e)}")
    
    def _on_targets_changed(self):
        """Обработка изменения целевых значений."""
        self.config.target_values = self.targets_widget.get_target_values()
    
    def _update_preview(self):
        """Обновить предпросмотр данных."""
        if self.filtered_data is None:
            return
        
        data = self.filtered_data.head(100)  # Показываем первые 100 строк
        
        self.data_preview.setRowCount(len(data))
        self.data_preview.setColumnCount(len(data.columns))
        self.data_preview.setHorizontalHeaderLabels(list(data.columns))
        
        for row_idx, row in data.iterrows():
            for col_idx, value in enumerate(row):
                if pd.isna(value):
                    item = QTableWidgetItem("")
                elif hasattr(value, 'strftime'):
                    item = QTableWidgetItem(value.strftime('%d.%m.%Y %H:%M:%S'))
                else:
                    item = QTableWidgetItem(str(round(value, 2)) if isinstance(value, float) else str(value))
                self.data_preview.setItem(row_idx, col_idx, item)
    
    def _generate_report(self):
        """Сгенерировать Excel-отчет."""
        if self.filtered_data is None:
            QMessageBox.warning(self, "Предупреждение", "Нет данных для экспорта")
            return
        
        # Обновление конфигурации
        self.config.test_name = self.edit_test_name.text()
        self.config.lab_technician = self.edit_lab_tech.text()
        self.config.notes = self.edit_notes.toPlainText()
        self.config.channel_mapping = self.schema_widget.get_channel_mapping()
        self.config.extra_channels = self.extra_channels_widget.get_mapping()
        self.config.target_values = self.targets_widget.get_target_values()
        
        # Выбор файла для сохранения
        default_name = f"Отчет_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчет",
            default_name,
            "Excel файлы (*.xlsx);;Все файлы (*.*)"
        )
        
        if not file_path:
            return
        
        try:
            self.statusBar.showMessage("Генерация отчета...")
            QApplication.processEvents()
            
            # Генерация отчета
            if self.current_schema is None:
                self.current_schema = get_fridge_schema(self.config.fridge_type)
            
            generator = ExcelReportGenerator(self.config, self.current_schema)
            generator.generate(self.filtered_data, file_path)
            
            self.statusBar.showMessage(f"Отчет сохранен: {file_path}")
            
            QMessageBox.information(
                self,
                "Успешно",
                f"Отчет успешно сгенерирован:\n{file_path}"
            )
            
            # Открыть файл
            reply = QMessageBox.question(
                self,
                "Открыть файл",
                "Открыть сгенерированный отчет?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                os.startfile(file_path)
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать отчет:\n{str(e)}")
            self.statusBar.showMessage("Ошибка генерации отчета")
    
    def _show_about(self):
        """Показать диалог о программе."""
        QMessageBox.about(
            self,
            "О программе",
            "<h2>Обработка данных холодильников</h2>"
            "<p>Версия: 1.0.0</p>"
            "<p>Программа для загрузки, анализа данных с датчиков холодильников "
            "и автоматического формирования отчета в Excel.</p>"
            "<p>© 2024</p>"
        )


def run_app():
    """Запустить приложение."""
    app = QApplication(sys.argv)
    
    # Настройка стиля
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
