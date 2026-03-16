"""
Генератор Excel-отчетов для данных холодильников.
"""
import io
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import (
    Font, Fill, PatternFill, Alignment, Border, Side, Color
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, Reference
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.table import Table, TableStyleInfo

from .models import ReportConfig, FridgeSchema, FridgeType, TargetValues


class ExcelReportGenerator:
    """Генератор Excel-отчетов для испытаний холодильников."""
    
    # Цвета для групп датчиков
    COLOR_GROUPS = {
        'temperature_1': 'ADD8E6',  # Голубой - верхние датчики
        'temperature_2': 'FFE4C4',  # Бежевый - нижние датчики
        'temperature_3': '98FB98',  # Зеленый - ступенька
        'power': 'FFB6C1',          # Розовый - мощность
        'current': 'DDA0DD',        # Фиолетовый - токи
        'humidity': '87CEEB',       # Небесный - влажность
        'highlight': 'FFFF00',      # Желтый - достижение цели
    }
    
    def __init__(self, config: ReportConfig, schema: FridgeSchema):
        self.config = config
        self.schema = schema
        self.wb: Optional[Workbook] = None
        self.ws = None
    
    def generate(self, data: pd.DataFrame, output_path: str) -> str:
        """
        Сгенерировать полный отчет.
        
        Args:
            data: DataFrame с обработанными данными
            output_path: Путь для сохранения файла
            
        Returns:
            Путь к сохраненному файлу
        """
        self.wb = Workbook()
        self.ws = self.wb.active
        self.ws.title = "Отчет"
        
        # 1. Заголовок и информация об испытании
        self._add_header()
        
        # 2. Основная таблица данных
        self._add_data_table(data)
        
        # 3. Таблица мин/макс значений
        self._add_min_max_table(data)
        
        # 4. Графики
        self._add_charts(data)
        
        # 5. Оформление для печати
        self._setup_print_layout()
        
        # Сохранение
        self.wb.save(output_path)
        return output_path
    
    def _add_header(self):
        """Добавить заголовок отчета."""
        ws = self.ws
        
        # Название испытания
        ws['A1'] = "ОТЧЕТ ПО ИСПЫТАНИЮ ХОЛОДИЛЬНИКА"
        ws['A1'].font = Font(bold=True, size=16)
        ws['A1'].alignment = Alignment(horizontal='center')
        
        #Merge cells for header
        ws.merge_cells('A1:G1')
        
        # Информация
        info_start_row = 3
        ws[f'A{info_start_row}'] = "Название испытания:"
        ws[f'B{info_start_row}'] = self.config.test_name or "____________"
        
        ws[f'A{info_start_row + 1}'] = "ФИО лаборанта:"
        ws[f'B{info_start_row + 1}'] = self.config.lab_technician or "____________"
        
        ws[f'A{info_start_row + 2}'] = "Тип холодильника:"
        ws[f'B{info_start_row + 2}'] = self.config.fridge_type.value
        
        ws[f'A{info_start_row + 3}'] = "Дата формирования отчета:"
        ws[f'B{info_start_row + 3}'] = datetime.now().strftime('%d.%m.%Y %H:%M:%S')
        
        ws[f'A{info_start_row + 4}'] = "Заметки:"
        ws.merge_cells(f'B{info_start_row + 4}:G{info_start_row + 4}')
        ws[f'B{info_start_row + 4}'] = self.config.notes or "____________"
        
        # Применение стилей
        label_font = Font(bold=True)
        for row in range(info_start_row, info_start_row + 5):
            ws[f'A{row}'].font = label_font
    
    def _add_data_table(self, data: pd.DataFrame):
        """Добавить основную таблицу данных."""
        ws = self.ws
        
        # Начальная строка для таблицы
        table_start_row = 12
        
        # Заголовки таблицы
        headers = ['№', 'Время от начала', 'Время (ДД.ММ.ГГ чч:мм:сс)']
        
        # Добавляем заголовки для каналов по схеме
        for position_name, channel in self.config.channel_mapping.items():
            if channel:
                headers.append(f"{position_name} ({channel})")
        
        # Дополнительные каналы
        for sensor_name, channel in self.config.extra_channels.items():
            if channel:
                headers.append(f"{sensor_name} ({channel})")
        
        # Запись заголовков
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=table_start_row, column=col, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.fill = PatternFill(start_color='D3D3D3', end_color='D3D3D3', fill_type='solid')
        
        # Подготовка данных
        data_with_elapsed = self._add_elapsed_time_column(data)
        
        # Запись данных
        start_time = data_with_elapsed['Время'].min() if 'Время' in data_with_elapsed.columns else None
        
        for row_idx, (data_row_idx, row) in enumerate(data_with_elapsed.iterrows(), start=1):
            ws_row = table_start_row + row_idx
            
            # Номер строки
            ws.cell(row=ws_row, column=1, value=row_idx)
            
            # Время от начала
            if 'Время_от_начала_формат' in row:
                ws.cell(row=ws_row, column=2, value=row['Время_от_начала_формат'])
            elif 'Время_от_начала' in row:
                elapsed = row['Время_от_начала']
                hours = int(elapsed // 3600)
                minutes = int((elapsed % 3600) // 60)
                secs = int(elapsed % 60)
                ws.cell(row=ws_row, column=2, value=f"{hours:02d}:{minutes:02d}:{secs:02d}")
            
            # Время в формате
            if 'Время_формат' in row:
                ws.cell(row=ws_row, column=3, value=row['Время_формат'])
            elif 'Время' in row and hasattr(row['Время'], 'strftime'):
                ws.cell(row=ws_row, column=3, value=row['Время'].strftime('%d.%m.%Y %H:%M:%S'))
            
            # Каналы по схеме
            col_offset = 3
            for col_idx, (position_name, channel) in enumerate(self.config.channel_mapping.items()):
                if channel and channel in row:
                    value = row[channel]
                    if pd.notna(value):
                        ws.cell(row=ws_row, column=col_offset + col_idx + 1, value=round(value, 2))
            
            # Дополнительные каналы
            extra_col_start = col_offset + len([c for c in self.config.channel_mapping.values() if c])
            for extra_idx, (sensor_name, channel) in enumerate(self.config.extra_channels.items()):
                if channel and channel in row:
                    value = row[channel]
                    if pd.notna(value):
                        ws.cell(row=ws_row, column=extra_col_start + extra_idx + 1, value=round(value, 2))
            
            # Цветовая индикация для достижения целевых значений
            self._apply_target_highlighting(ws, ws_row, row, data_with_elapsed, start_time)
        
        # Применение границ ко всей таблице
        total_cols = len(headers)
        total_rows = len(data_with_elapsed) + 1
        self._apply_borders(ws, table_start_row, 1, table_start_row + total_rows, total_cols)
        
        # Создание таблицы Excel
        table_ref = f"A{table_start_row}:{get_column_letter(total_cols)}{table_start_row + total_rows}"
        table = Table(displayName="DataTable", ref=table_ref)
        table.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False
        )
        ws.add_table(table)
    
    def _add_elapsed_time_column(self, data: pd.DataFrame) -> pd.DataFrame:
        """Добавить колонку времени от начала испытания."""
        df = data.copy()
        
        if 'Время' not in df.columns:
            return df
        
        start_time = df['Время'].min()
        
        def calc_elapsed(time_val):
            if pd.isna(time_val):
                return 0.0
            delta = time_val - start_time
            return delta.total_seconds()
        
        df['Время_от_начала'] = df['Время'].apply(calc_elapsed)
        
        def format_elapsed(seconds):
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = int(seconds % 60)
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        
        df['Время_от_начала_формат'] = df['Время_от_начала'].apply(format_elapsed)
        
        return df
    
    def _apply_target_highlighting(
        self,
        ws,
        row: int,
        data_row: pd.Series,
        full_data: pd.DataFrame,
        start_time: Any
    ):
        """Применить подсветку для строк с достижением целевых значений."""
        targets = self.config.target_values
        highlight_fill = PatternFill(
            start_color=self.COLOR_GROUPS['highlight'],
            end_color=self.COLOR_GROUPS['highlight'],
            fill_type='solid'
        )
        
        should_highlight = False
        
        # Проверка температуры
        if targets.check_temperature and targets.target_temperature is not None:
            for channel in self.config.channel_mapping.values():
                if channel and channel in data_row:
                    val = data_row[channel]
                    if pd.notna(val) and val <= targets.target_temperature:
                        should_highlight = True
                        break
        
        # Проверка влажности
        if targets.check_humidity and targets.target_humidity is not None:
            for channel in self.config.extra_channels.values():
                if channel and channel in data_row:
                    val = data_row[channel]
                    if pd.notna(val) and val >= targets.target_humidity:
                        should_highlight = True
                        break
        
        # Проверка уменьшения мощности
        if targets.check_power_decrease:
            # Логика проверки уменьшения мощности
            pass
        
        if should_highlight:
            for col in range(1, ws.max_column + 1):
                cell = ws.cell(row=row, column=col)
                cell.fill = highlight_fill
    
    def _add_min_max_table(self, data: pd.DataFrame):
        """Добавить таблицу минимальных и максимальных значений."""
        ws = self.ws
        
        # Найти последнюю заполненную строку
        start_row = ws.max_row + 3
        
        # Заголовок
        ws[f'A{start_row}'] = "МИНИМАЛЬНЫЕ И МАКСИМАЛЬНЫЕ ЗНАЧЕНИЯ"
        ws[f'A{start_row}'].font = Font(bold=True, size=14)
        ws.merge_cells(f'A{start_row}:D{start_row}')
        
        # Заголовки таблицы
        headers_row = start_row + 2
        ws[f'A{headers_row}'] = "Датчик"
        ws[f'B{headers_row}'] = "Мин."
        ws[f'C{headers_row}'] = "Макс."
        ws[f'D{headers_row}'] = "Среднее"
        
        for col in range(1, 5):
            cell = ws.cell(row=headers_row, column=col)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')
        
        # Сбор всех каналов
        all_channels = {}
        for position, channel in self.config.channel_mapping.items():
            if channel:
                all_channels[position] = channel
        for sensor, channel in self.config.extra_channels.items():
            if channel:
                all_channels[sensor] = channel
        
        # Запись статистики
        data_row = headers_row + 1
        for position, channel in all_channels.items():
            if channel in data.columns:
                col_data = data[channel].dropna()
                if len(col_data) > 0:
                    ws[f'A{data_row}'] = position
                    ws[f'B{data_row}'] = round(col_data.min(), 2)
                    ws[f'C{data_row}'] = round(col_data.max(), 2)
                    ws[f'D{data_row}'] = round(col_data.mean(), 2)
                    data_row += 1
        
        # Границы
        self._apply_borders(ws, headers_row, 1, data_row - 1, 4)
    
    def _add_charts(self, data: pd.DataFrame):
        """Добавить графики."""
        ws = self.ws
        
        # Найти позицию для графиков
        chart_start_row = ws.max_row + 3
        
        # График температур
        temp_chart = LineChart()
        temp_chart.title = "График температур"
        temp_chart.style = 13
        temp_chart.y_axis.title = 'Температура (°C)'
        temp_chart.x_axis.title = 'Время'
        temp_chart.width = 15
        temp_chart.height = 10
        
        # Добавление серий для температурных каналов
        series_added = 0
        for position, channel in self.config.channel_mapping.items():
            if channel and channel in data.columns:
                # Найти колонку с данными
                col_letter = get_column_letter(self._find_column_index(ws, channel) or 1)
                
                if series_added == 0:
                    # Первая серия - определяем диапазон
                    data_ref = Reference(ws, min_col=self._find_column_index(ws, channel),
                                        min_row=13, max_row=12 + len(data))
                    cats_ref = Reference(ws, min_col=2, min_row=13, max_row=12 + len(data))
                    
                    temp_chart.add_data(data_ref, titles_from_data=True)
                    temp_chart.set_categories(cats_ref)
                else:
                    data_ref = Reference(ws, min_col=self._find_column_index(ws, channel),
                                        min_row=13, max_row=12 + len(data))
                    temp_chart.add_data(data_ref, titles_from_data=True)
                
                series_added += 1
                if series_added >= 5:  # Ограничим количество серий
                    break
        
        if series_added > 0:
            ws.add_chart(temp_chart, f"A{chart_start_row}")
        
        # График влажности (если есть)
        humidity_chart = LineChart()
        humidity_chart.title = "Влажность"
        humidity_chart.style = 13
        humidity_chart.y_axis.title = 'Влажность (%)'
        humidity_chart.x_axis.title = 'Время'
        humidity_chart.width = 15
        humidity_chart.height = 10

        for sensor, channel in self.config.extra_channels.items():
            if channel and channel in data.columns and 'влажн' in sensor.lower():
                col_idx = self._find_column_index(ws, channel)
                if col_idx:
                    data_ref = Reference(ws, min_col=col_idx,
                                        min_row=13, max_row=12 + len(data))
                    cats_ref = Reference(ws, min_col=2, min_row=13, max_row=12 + len(data))

                    humidity_chart.add_data(data_ref, titles_from_data=True)
                    humidity_chart.set_categories(cats_ref)
                    break

        if len(humidity_chart.series) > 0:
            ws.add_chart(humidity_chart, f"A{chart_start_row + 12}")
    
    def _find_column_index(self, ws, channel_name: str) -> Optional[int]:
        """Найти индекс колонки по имени канала."""
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=12, column=col).value
            if cell_value and channel_name in str(cell_value):
                return col
        return None
    
    def _apply_borders(self, ws, start_row: int, start_col: int, end_row: int, end_col: int):
        """Применить границы к диапазону ячеек."""
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for row in range(start_row, end_row + 1):
            for col in range(start_col, end_col + 1):
                cell = ws.cell(row=row, column=col)
                cell.border = thin_border
    
    def _setup_print_layout(self):
        """Настроить параметры страницы для печати А4."""
        ws = self.ws
        
        # Параметры страницы
        ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToPage = True
        ws.page_setup.fitToHeight = 0  # Не ограничивать по высоте
        ws.page_setup.fitToWidth = 1   # Уместить в 1 страницу по ширине

        # Поля
        ws.page_margins.left = 0.5
        ws.page_margins.right = 0.5
        ws.page_margins.top = 0.75
        ws.page_margins.bottom = 0.75
        ws.page_margins.header = 0.3
        ws.page_margins.footer = 0.3

        # Колонтитулы
        from openpyxl.worksheet.header_footer import HeaderFooter
        hf = HeaderFooter()
        hf.center = "&C&12&BОтчет по испытанию холодильника"
        hf.right = "&D &T"
        ws.oddHeader = hf.center
        ws.oddFooter = hf.right
    
    def generate_to_buffer(self, data: pd.DataFrame) -> io.BytesIO:
        """Сгенерировать отчет в буфер (для GUI)."""
        import tempfile
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name
        
        self.generate(data, temp_path)
        
        with open(temp_path, 'rb') as f:
            buffer = io.BytesIO(f.read())
        
        import os
        os.unlink(temp_path)
        
        return buffer
