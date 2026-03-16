"""
Тестовый скрипт для проверки работы приложения.
"""
import sys
import os

# Добавляем путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from holod_app.dat_parser import DatParser
from holod_app.models import FridgeType, get_fridge_schema, ReportConfig, TargetValues
from holod_app.excel_generator import ExcelReportGenerator

def test_full_cycle():
    """Тест полного цикла обработки."""
    print("=" * 50)
    print("ТЕСТ ПОЛНОГО ЦИКЛА ОБРАБОТКИ ДАННЫХ")
    print("=" * 50)
    
    # 1. Загрузка данных
    print("\n1. Загрузка данных из test_data.dat...")
    parser = DatParser()
    data = parser.parse_file('test_data.dat')
    print(f"   Загружено строк: {len(data)}")
    print(f"   Каналы: {parser.get_channels()}")
    
    # 2. Добавление времени от начала
    print("\n2. Добавление времени от начала испытания...")
    data = parser.add_elapsed_time(data)
    print(f"   Колонки: {list(data.columns)}")
    
    # 3. Фильтрация (опционально)
    print("\n3. Фильтрация данных...")
    filtered_data = parser.filter_by_time(start_seconds=0, end_seconds=3600)
    print(f"   Отфильтровано строк (0-3600 сек): {len(filtered_data)}")
    
    # 4. Конфигурация
    print("\n4. Настройка конфигурации...")
    config = ReportConfig(
        fridge_type=FridgeType.ONE_DOOR_WITH_STEP,
        channel_mapping={
            'T1': 'С310', 'T2': 'С311', 'T3': 'С320',
            'T4': 'С321', 'T5': 'С322'
        },
        extra_channels={
            'Температура в камере': 'С531',
            'Влажность в камере': 'С532',
            'Мощность': 'С410',
            'Ток': 'С411'
        },
        target_values=TargetValues(
            check_temperature=True,
            target_temperature=5.0,
            check_humidity=True,
            target_humidity=60.0
        ),
        test_name='Тестовое испытание холодильника',
        lab_technician='Иванов Иван Иванович',
        notes='Автоматический тест'
    )
    print(f"   Тип холодильника: {config.fridge_type.value}")
    print(f"   Каналы схемы: {config.channel_mapping}")
    print(f"   Доп. каналы: {config.extra_channels}")
    
    # 5. Получение схемы
    print("\n5. Получение схемы холодильника...")
    schema = get_fridge_schema(FridgeType.ONE_DOOR_WITH_STEP)
    print(f"   Позиции датчиков: {len(schema.positions)}")
    print(f"   Доп. датчики: {schema.extra_sensors}")
    
    # 6. Генерация отчета
    print("\n6. Генерация Excel отчета...")
    import tempfile
    output_path = os.path.join(tempfile.gettempdir(), 'holod_report_test.xlsx')
    
    generator = ExcelReportGenerator(config, schema)
    result_path = generator.generate(filtered_data, output_path)
    print(f"   Отчет сохранен: {result_path}")
    print(f"   Файл существует: {os.path.exists(result_path)}")
    
    # 7. Проверка файла
    if os.path.exists(result_path):
        file_size = os.path.getsize(result_path)
        print(f"   Размер файла: {file_size} байт")
        print(f"\n   ОТКРЫТИЕ ФАЙЛА...")
        os.startfile(result_path)
    
    print("\n" + "=" * 50)
    print("ТЕСТ ЗАВЕРШЕН УСПЕШНО!")
    print("=" * 50)
    
    return True


if __name__ == "__main__":
    try:
        test_full_cycle()
    except Exception as e:
        print(f"\nОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
