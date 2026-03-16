"""
Модели данных для схем холодильников и конфигурации.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum


class FridgeType(Enum):
    """Типы холодильников."""
    ONE_DOOR_WITH_STEP = "1 дверь со ступенькой"
    ONE_DOOR_WITHOUT_STEP = "1 дверь без ступеньки"
    TWO_DOOR_WITH_STEP = "2 двери со ступенькой"
    TWO_DOOR_WITHOUT_STEP = "2 двери без ступеньки"


@dataclass
class SensorPosition:
    """Позиция датчика на схеме."""
    name: str  # T1, T2, etc.
    default_channel: str = ""
    x: float = 0.0
    y: float = 0.0
    color: str = "#ADD8E6"  # Светло-голубой по умолчанию
    group: str = "temperature"  # temperature, power, current, etc.


@dataclass
class FridgeSchema:
    """Схема холодильника с позициями датчиков."""
    fridge_type: FridgeType
    positions: List[SensorPosition] = field(default_factory=list)
    width: int = 400
    height: int = 600
    
    # Дополнительные датчики (не на схеме)
    extra_sensors: List[str] = field(default_factory=list)
    
    # Цветовые группы для датчиков
    color_groups: Dict[str, str] = field(default_factory=dict)


def get_fridge_schema(fridge_type: FridgeType) -> FridgeSchema:
    """
    Получить схему для указанного типа холодильника.
    
    Args:
        fridge_type: Тип холодильника
        
    Returns:
        FridgeSchema с позициями датчиков
    """
    if fridge_type == FridgeType.ONE_DOOR_WITH_STEP:
        return _create_one_door_with_step_schema()
    elif fridge_type == FridgeType.ONE_DOOR_WITHOUT_STEP:
        return _create_one_door_without_step_schema()
    elif fridge_type == FridgeType.TWO_DOOR_WITH_STEP:
        return _create_two_door_with_step_schema()
    elif fridge_type == FridgeType.TWO_DOOR_WITHOUT_STEP:
        return _create_two_door_without_step_schema()
    
    raise ValueError(f"Неизвестный тип холодильника: {fridge_type}")


def _create_one_door_with_step_schema() -> FridgeSchema:
    """Схема: 1 дверь со ступенькой."""
    schema = FridgeSchema(
        fridge_type=FridgeType.ONE_DOOR_WITH_STEP,
        width=350,
        height=500,
        color_groups={
            'T1': '#ADD8E6',  # Голубой
            'T2': '#ADD8E6',
            'T3': '#ADD8E6',
            'T4': '#ADD8E6',
            'T5': '#ADD8E6',
            'T6': '#FFE4C4',  # Бежевый
            'T7': '#FFE4C4',
            'T8': '#FFE4C4',
            'T9': '#FFE4C4',
            'T10': '#FFE4C4',
        }
    )
    
    # Позиции датчиков для 1 двери со ступенькой
    # Ступенька обычно внизу
    schema.positions = [
        SensorPosition("T1", "", 50, 80, "#ADD8E6", "temperature"),
        SensorPosition("T2", "", 175, 80, "#ADD8E6", "temperature"),
        SensorPosition("T3", "", 300, 80, "#ADD8E6", "temperature"),
        SensorPosition("T4", "", 50, 200, "#ADD8E6", "temperature"),
        SensorPosition("T5", "", 175, 200, "#ADD8E6", "temperature"),
        SensorPosition("T6", "", 300, 200, "#ADD8E6", "temperature"),
        SensorPosition("T7", "", 50, 320, "#FFE4C4", "temperature"),
        SensorPosition("T8", "", 175, 320, "#FFE4C4", "temperature"),
        SensorPosition("T9", "", 300, 320, "#FFE4C4", "temperature"),
        # Ступенька
        SensorPosition("T10", "", 175, 420, "#FFE4C4", "temperature"),
    ]
    
    # Дополнительные датчики
    schema.extra_sensors = [
        "Tc фильтра",
        "Tc всасывания", 
        "Tcompr",
        "Температура в камере",
        "Влажность в камере",
        "Мощность",
        "Ток"
    ]
    
    return schema


def _create_one_door_without_step_schema() -> FridgeSchema:
    """Схема: 1 дверь без ступеньки."""
    schema = FridgeSchema(
        fridge_type=FridgeType.ONE_DOOR_WITHOUT_STEP,
        width=350,
        height=450,
        color_groups={
            'T1': '#ADD8E6',
            'T2': '#ADD8E6',
            'T3': '#ADD8E6',
            'T4': '#ADD8E6',
            'T5': '#ADD8E6',
            'T6': '#ADD8E6',
            'T7': '#ADD8E6',
            'T8': '#ADD8E6',
            'T9': '#ADD8E6',
        }
    )
    
    # Позиции датчиков для 1 двери без ступеньки
    schema.positions = [
        SensorPosition("T1", "", 50, 60, "#ADD8E6", "temperature"),
        SensorPosition("T2", "", 175, 60, "#ADD8E6", "temperature"),
        SensorPosition("T3", "", 300, 60, "#ADD8E6", "temperature"),
        SensorPosition("T4", "", 50, 150, "#ADD8E6", "temperature"),
        SensorPosition("T5", "", 175, 150, "#ADD8E6", "temperature"),
        SensorPosition("T6", "", 300, 150, "#ADD8E6", "temperature"),
        SensorPosition("T7", "", 50, 240, "#ADD8E6", "temperature"),
        SensorPosition("T8", "", 175, 240, "#ADD8E6", "temperature"),
        SensorPosition("T9", "", 300, 240, "#ADD8E6", "temperature"),
    ]
    
    schema.extra_sensors = [
        "Tc фильтра",
        "Tc всасывания",
        "Tcompr",
        "Температура в камере",
        "Влажность в камере",
        "Мощность",
        "Ток"
    ]
    
    return schema


def _create_two_door_with_step_schema() -> FridgeSchema:
    """Схема: 2 двери со ступенькой."""
    schema = FridgeSchema(
        fridge_type=FridgeType.TWO_DOOR_WITH_STEP,
        width=400,
        height=600,
        color_groups={
            'T1': '#ADD8E6',  # Верхняя камера (голубой)
            'T2': '#ADD8E6',
            'T3': '#ADD8E6',
            'T4': '#ADD8E6',
            'T5': '#ADD8E6',
            'T6': '#FFE4C4',  # Нижняя камера (бежевый)
            'T7': '#FFE4C4',
            'T8': '#FFE4C4',
            'T9': '#FFE4C4',
            'T10': '#FFE4C4',
            'T11': '#98FB98',  # Ступенька (зеленоватый)
            'T12': '#98FB98',
        }
    )
    
    # Разделитель между дверьми
    divider_y = 280
    
    schema.positions = [
        # Верхняя камера
        SensorPosition("T1", "", 50, 60, "#ADD8E6", "temperature"),
        SensorPosition("T2", "", 200, 60, "#ADD8E6", "temperature"),
        SensorPosition("T3", "", 350, 60, "#ADD8E6", "temperature"),
        SensorPosition("T4", "", 50, 160, "#ADD8E6", "temperature"),
        SensorPosition("T5", "", 200, 160, "#ADD8E6", "temperature"),
        
        # Нижняя камера
        SensorPosition("T6", "", 50, divider_y + 40, "#FFE4C4", "temperature"),
        SensorPosition("T7", "", 200, divider_y + 40, "#FFE4C4", "temperature"),
        SensorPosition("T8", "", 350, divider_y + 40, "#FFE4C4", "temperature"),
        SensorPosition("T9", "", 50, divider_y + 140, "#FFE4C4", "temperature"),
        SensorPosition("T10", "", 200, divider_y + 140, "#FFE4C4", "temperature"),
        
        # Ступенька
        SensorPosition("T11", "", 125, divider_y + 240, "#98FB98", "temperature"),
        SensorPosition("T12", "", 275, divider_y + 240, "#98FB98", "temperature"),
    ]
    
    schema.extra_sensors = [
        "Tc фильтра",
        "Tc всасывания",
        "Tcompr",
        "Температура в камере",
        "Влажность в камере",
        "Температура в морозилке",
        "Мощность",
        "Ток"
    ]
    
    return schema


def _create_two_door_without_step_schema() -> FridgeSchema:
    """Схема: 2 двери без ступеньки."""
    schema = FridgeSchema(
        fridge_type=FridgeType.TWO_DOOR_WITHOUT_STEP,
        width=400,
        height=550,
        color_groups={
            'T1': '#ADD8E6',  # Верхняя камера
            'T2': '#ADD8E6',
            'T3': '#ADD8E6',
            'T4': '#ADD8E6',
            'T5': '#ADD8E6',
            'T6': '#FFE4C4',  # Нижняя камера
            'T7': '#FFE4C4',
            'T8': '#FFE4C4',
            'T9': '#FFE4C4',
            'T10': '#FFE4C4',
        }
    )
    
    divider_y = 260
    
    schema.positions = [
        # Верхняя камера
        SensorPosition("T1", "", 50, 60, "#ADD8E6", "temperature"),
        SensorPosition("T2", "", 200, 60, "#ADD8E6", "temperature"),
        SensorPosition("T3", "", 350, 60, "#ADD8E6", "temperature"),
        SensorPosition("T4", "", 50, 160, "#ADD8E6", "temperature"),
        SensorPosition("T5", "", 200, 160, "#ADD8E6", "temperature"),
        
        # Нижняя камера
        SensorPosition("T6", "", 50, divider_y + 40, "#FFE4C4", "temperature"),
        SensorPosition("T7", "", 200, divider_y + 40, "#FFE4C4", "temperature"),
        SensorPosition("T8", "", 350, divider_y + 40, "#FFE4C4", "temperature"),
        SensorPosition("T9", "", 50, divider_y + 140, "#FFE4C4", "temperature"),
        SensorPosition("T10", "", 200, divider_y + 140, "#FFE4C4", "temperature"),
    ]
    
    schema.extra_sensors = [
        "Tc фильтра",
        "Tc всасывания",
        "Tcompr",
        "Температура в камере",
        "Влажность в камере",
        "Температура в морозилке",
        "Мощность",
        "Ток"
    ]
    
    return schema


@dataclass
class ChannelMapping:
    """Маппинг каналов для схемы."""
    position_name: str
    channel: str = ""  # Пустой = датчик не подключен


@dataclass
class TargetValues:
    """Целевые значения для анализа."""
    target_temperature: Optional[float] = None  # Целевая температура
    target_humidity: Optional[float] = None     # Целевая влажность
    min_power: Optional[float] = None           # Минимальная мощность
    max_power: Optional[float] = None           # Максимальная мощность
    target_current: Optional[float] = None      # Целевой ток
    
    # Флаги для выбора критериев
    check_temperature: bool = False
    check_humidity: bool = False
    check_power_decrease: bool = False
    check_current: bool = False


@dataclass
class TimeFilter:
    """Настройки фильтрации по времени."""
    mode: str = "full"  # full, from_start, from_end, between
    start_seconds: float = 0.0
    end_seconds: float = 0.0
    start_datetime: Optional[str] = None
    end_datetime: Optional[str] = None


@dataclass
class ReportConfig:
    """Конфигурация отчета."""
    fridge_type: FridgeType
    channel_mapping: Dict[str, str] = field(default_factory=dict)
    extra_channels: Dict[str, str] = field(default_factory=dict)
    target_values: TargetValues = field(default_factory=TargetValues)
    time_filter: TimeFilter = field(default_factory=TimeFilter)
    test_name: str = ""
    lab_technician: str = ""
    notes: str = ""
