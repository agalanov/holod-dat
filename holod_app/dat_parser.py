"""
Модуль для парсинга .dat файлов с данными датчиков.
"""
import re
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import pandas as pd


class DatParser:
    """Парсер файлов .dat с данными датчиков холодильников."""
    
    # Значения, которые следует отбрасывать
    INVALID_VALUES = {0, -9999, -999, None}
    
    # Известные типы каналов
    KNOWN_CHANNELS = {
        'temperature_camera': ['С531'],  # Температура в камере
        'humidity_camera': ['С532'],     # Влажность в камере
        'thermocouples': [],              # Термопары Т1-Т5 (С310+)
        'power_current': [],              # Токи мощности (С410+)
    }
    
    def __init__(self):
        self.data: Optional[pd.DataFrame] = None
        self.channels: List[str] = []
        self.start_time: Optional[datetime] = None
        self.file_path: Optional[str] = None
    
    def parse_file(self, file_path: str) -> pd.DataFrame:
        """
        Parse .dat file and return DataFrame with cleaned data.
        
        Args:
            file_path: Path to the .dat file
            
        Returns:
            DataFrame with parsed and cleaned data
        """
        self.file_path = file_path
        
        # Попытка чтения с разными кодировками
        encodings = ['utf-8', 'cp1251', 'latin-1', 'utf-8-sig']
        content = None
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue
        
        if content is None:
            raise ValueError(f"Не удалось прочитать файл {file_path} с поддерживаемыми кодировками")
        
        # Разбор содержимого файла
        lines = content.strip().split('\n')
        
        # Поиск заголовков (названий каналов)
        headers = self._parse_headers(lines)
        
        # Поиск данных
        data_rows = self._parse_data(lines, len(headers))
        
        # Создание DataFrame
        if not data_rows:
            raise ValueError("Файл не содержит данных")
        
        self.data = pd.DataFrame(data_rows, columns=headers)
        self.channels = headers
        
        # Обработка данных
        self._clean_data()
        self._convert_time()
        
        return self.data
    
    def _parse_headers(self, lines: List[str]) -> List[str]:
        """Извлечь заголовки каналов из файла."""
        headers = []

        # Первая непустая строка - заголовки
        for line in lines:
            line = line.strip()
            if line:
                # Разделение по табуляции, запятым, точкам с запятой или нескольким пробелам
                parts = re.split(r'[\t,;]+| {2,}', line)
                parts = [p.strip() for p in parts if p.strip()]

                if len(parts) > 1:
                    headers = parts
                    break

        if not headers:
            raise ValueError("Не удалось определить заголовки каналов")

        return headers
    
    def _parse_data(self, lines: List[str], num_columns: int) -> List[List[float]]:
        """Извлечь числовые данные из файла."""
        data_rows = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Разделение строки на значения
            parts = re.split(r'[\t,;]+| {2,}', line)
            parts = [p.strip() for p in parts if p.strip()]
            
            # Попытка преобразовать в числа
            row = []
            valid_row = True
            
            for part in parts:
                try:
                    value = float(part.replace(',', '.'))
                    row.append(value)
                except ValueError:
                    # Если это не число, пропускаем строку (возможно заголовок)
                    valid_row = False
                    break
            
            if valid_row and len(row) == num_columns:
                data_rows.append(row)
        
        return data_rows
    
    def _clean_data(self):
        """Очистка данных: удаление недопустимых значений, округление."""
        if self.data is None:
            return
        
        # Замена недопустимых значений на NaN
        for col in self.data.columns:
            self.data[col] = pd.to_numeric(self.data[col], errors='coerce')
            for invalid in self.INVALID_VALUES:
                if invalid is not None:
                    self.data.loc[self.data[col] == invalid, col] = float('nan')
        
        # Округление до сотых
        numeric_cols = self.data.select_dtypes(include=['float64']).columns
        self.data[numeric_cols] = self.data[numeric_cols].round(2)
    
    def _convert_time(self):
        """
        Конвертация времени из относительных секунд в формат ДД.ММ.ГГ чч:мм:сс.
        Предполагается, что первый столбец - это время в секундах.
        """
        if self.data is None or len(self.data.columns) == 0:
            return

        time_col = self.data.columns[0]

        # Проверка, что это время (значения возрастают, начинаются с 0 или небольшого числа)
        first_values = self.data[time_col].dropna().head(10)

        if len(first_values) == 0:
            return

        # Базовая дата для относительного времени
        self.start_time = datetime(2024, 1, 1, 0, 0, 0)

        # Конвертация секунд в datetime
        def seconds_to_datetime(seconds):
            if pd.isna(seconds):
                return pd.NaT
            return self.start_time + timedelta(seconds=float(seconds))

        self.data[time_col] = self.data[time_col].apply(seconds_to_datetime)

        # Переименование первого столбца
        old_name = self.data.columns[0]
        self.data.rename(columns={old_name: 'Время'}, inplace=True)

        # Форматирование для отображения
        self.data['Время_формат'] = self.data['Время'].apply(
            lambda x: x.strftime('%d.%m.%Y %H:%M:%S') if pd.notna(x) and hasattr(x, 'strftime') else ''
        )
    
    def get_channels(self) -> List[str]:
        """Вернуть список каналов (кроме времени)."""
        if self.data is None:
            return []
        
        # Исключаем столбцы времени
        time_cols = {'Время', 'Время_формат'}
        return [col for col in self.data.columns if col not in time_cols]
    
    def filter_by_time(
        self,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        start_seconds: Optional[float] = None,
        end_seconds: Optional[float] = None
    ) -> pd.DataFrame:
        """
        Фильтрация данных по временному отрезку.
        
        Args:
            start: Начальная дата/время
            end: Конечная дата/время
            start_seconds: Начальное время в секундах от начала
            end_seconds: Конечное время в секундах от начала
            
        Returns:
            Отфильтрованный DataFrame
        """
        if self.data is None:
            raise ValueError("Данные не загружены")
        
        df = self.data.copy()
        
        # Фильтрация по datetime
        if start is not None:
            df = df[df['Время'] >= start]
        
        if end is not None:
            df = df[df['Время'] <= end]
        
        # Фильтрация по относительным секундам
        if start_seconds is not None and self.start_time:
            start_dt = self.start_time + timedelta(seconds=start_seconds)
            df = df[df['Время'] >= start_dt]
        
        if end_seconds is not None and self.start_time:
            end_dt = self.start_time + timedelta(seconds=end_seconds)
            df = df[df['Время'] <= end_dt]
        
        return df.reset_index(drop=True)
    
    def get_channel_groups(self) -> Dict[str, List[str]]:
        """
        Группировка каналов по типам.
        
        Returns:
            Dict с группами каналов
        """
        if self.data is None:
            return {}
        
        groups = {
            'temperatures': [],      # Температуры с датчиков (С310+)
            'power': [],             # Мощность
            'current': [],           # Токи
            'humidity_camera': [],   # Влажность в камере
            'temp_camera': [],       # Температура в камере
            'other': []              # Остальные
        }
        
        for col in self.get_channels():
            if col in ['Время', 'Время_формат']:
                continue
            
            # Определение типа канала по названию
            if 'С531' in col or 'C531' in col:
                groups['temp_camera'].append(col)
            elif 'С532' in col or 'C532' in col:
                groups['humidity_camera'].append(col)
            elif 'С3' in col or 'C3' in col:
                # Термопары
                groups['temperatures'].append(col)
            elif 'С4' in col or 'C4' in col:
                # Токи/мощность
                groups['current'].append(col)
                groups['power'].append(col)
            else:
                groups['other'].append(col)
        
        return groups
    
    def add_elapsed_time(self, df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Добавить колонку с временем от начала испытания.
        
        Args:
            df: DataFrame для обработки или self.data
            
        Returns:
            DataFrame с добавленной колонкой
        """
        if df is None:
            df = self.data
        
        if df is None or 'Время' not in df.columns:
            raise ValueError("Данные не загружены или отсутствует колонка времени")
        
        # Вычисление времени от начала
        start_time = df['Время'].min()
        
        def calc_elapsed(time_val):
            if pd.isna(time_val):
                return 0.0
            delta = time_val - start_time
            return delta.total_seconds()
        
        df_copy = df.copy()
        df_copy['Время_от_начала'] = df_copy['Время'].apply(calc_elapsed)
        
        # Форматирование времени от начала
        def format_elapsed(seconds):
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = int(seconds % 60)
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        
        df_copy['Время_от_начала_формат'] = df_copy['Время_от_начала'].apply(format_elapsed)
        
        return df_copy
