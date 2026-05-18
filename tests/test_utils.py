import os
import pandas as pd
import pytest
from src.utils import load_transactions


def test_load_transactions_success(tmp_path):
    """Проверяет успешное чтение CSV-файла и корректную предобработку грязных данных."""
    # Создаем фейковый CSV-файл во временной папке pytest
    d = tmp_path / "sub"
    d.mkdir()
    p = d / "test_operations.csv"

    # Записываем тестовые строки, имитирующие реальные сырые данные (с запятыми, кавычками и пропусками)
    csv_content = (
        '"Дата операции",Дата платежа,Номер карты,Статус,"Сумма операции","Валюта операции","Сумма платежа","Валюта платежа",Кешбэк,Категория,MCC,Описание,"Бонусы (включая кешбэк)"\n'
        '31.12.2021 01:23:42,31.12.2021,*5091,OK,"-564,00",RUB,"-564,00",RUB,,Различные товары,5399,Ozon.ru,"5,00"\n'
        '31.12.2021 00:12:53,31.12.2021,,OK,"-800,00",RUB,"-800,00",RUB,,Переводы,,Константин Л.,"0,00"\n'
    )
    p.write_text(csv_content, encoding="utf-8")

    # Запускаем функцию загрузки
    df = load_transactions(str(p))

    # Проверка 1: Тип возвращаемого объекта и размер
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2

    # Проверка 2: Парсинг дат в формат datetime64
    assert pd.api.types.is_datetime64_any_dtype(df["Дата операции"])
    assert df["Дата операции"].iloc[0] == pd.Timestamp("2021-12-31 01:23:42")

    # Проверка 3: Конвертация сумм с запятыми в корректный тип float
    assert isinstance(df["Сумма платежа"].iloc[0], float)
    assert df["Сумма платежа"].iloc[0] == -564.00
    assert df["Сумма платежа"].iloc[1] == -800.00

    # Проверка 4: Очистка номеров карт от звездочек и сохранение пропусков (None / NaN)
    assert df["Номер карты"].iloc[0] == "5091"
    assert df["Номер карты"].iloc[1] is None or pd.isna(df["Номер карты"].iloc[1])

    # Проверка 5: Корректное заполнение пустых ячеек (Кешбэк) нулями вместо NaN
    assert df["Кешбэк"].iloc[0] == 0.0


def test_load_transactions_file_not_found():
    """Проверяет генерацию исключения FileNotFoundError при отсутствии файла."""
    with pytest.raises(FileNotFoundError):
        load_transactions("invalid/path/to/file.csv")
