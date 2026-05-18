import json
import os
from datetime import datetime
import pandas as pd
import pytest
from src.reports import spending_by_category, spending_by_weekday, file_writer_decorator


@pytest.fixture
def sample_report_df():
    """Фикстура с тестовыми данными расходов за разные даты для отчетов.

    Целевая дата отсчета в тестах: 31.12.2021.
    Окно 3 месяцев: с 01.10.2021 по 31.12.2021.
    """
    data = [
        {"Дата операции": pd.to_datetime("2021-12-31 12:00:00"), "Сумма платежа": -100.00, "Категория": "Супермаркеты"},
        {"Дата операции": pd.to_datetime("2021-12-30 15:00:00"), "Сумма платежа": -200.00, "Категория": "Супермаркеты"},
        {"Дата операции": pd.to_datetime("2021-11-15 09:00:00"), "Сумма платежа": -300.00, "Категория": "Супермаркеты"},
        {"Дата операции": pd.to_datetime("2021-11-22 18:00:00"), "Сумма платежа": -500.00, "Категория": "Супермаркеты"},
        {"Дата операции": pd.to_datetime("2021-10-10 14:00:00"), "Сумма платежа": -1000.00, "Категория": "Рестораны"},
        {"Дата операции": pd.to_datetime("2021-09-20 10:00:00"), "Сумма платежа": -400.00, "Категория": "Супермаркеты"},
        {"Дата операции": pd.to_datetime("2021-12-20 12:00:00"), "Сумма платежа": 5000.00, "Категория": "Супермаркеты"},
    ]
    return pd.DataFrame(data)


# ==========================================
# 1. ТЕСТЫ ДЕКОРАТОРА СОХРАНЕНИЯ В ФАЙЛ
# ==========================================
def test_decorator_without_parameters(sample_report_df):
    """Проверяет создание файла отчета с дефолтным именем при вызове без параметров в папке output."""
    # Запускаем отчет
    spending_by_category(sample_report_df, "Рестораны", "2021-12-31 23:59:59")

    # Ищем сгенерированный файл внутри папки output (так как декоратор сохраняет туда)
    output_dir = "output"
    assert os.path.exists(output_dir)

    generated_files = [f for f in os.listdir(output_dir) if
                       f.startswith("report_spending_by_category_") and f.endswith(".json")]
    assert len(generated_files) > 0

    target_file = os.path.join(output_dir, generated_files[0])

    with open(target_file, "r", encoding="utf-8") as f:
        data = json.load(f)
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["Категория"] == "Рестораны"

    os.remove(target_file)


def test_decorator_with_custom_filename(sample_report_df):
    """Проверяет запись отчета в файл с кастомным именем в папку output."""
    custom_filename = "custom_test_report.json"
    target_path = os.path.join("output", custom_filename)

    if os.path.exists(target_path):
        os.remove(target_path)

    @file_writer_decorator(custom_filename)
    def temporary_report(df):
        return df.head(1)

    temporary_report(sample_report_df)

    # Проверяем наличие файла по полному пути внутри папки output
    assert os.path.exists(target_path)

    with open(target_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        assert len(data) == 1

    os.remove(target_path)


# ==========================================
# 2. ТЕСТ ОТЧЕТА ТРАТ ПО КАТЕГОРИИ
# ==========================================
def test_spending_by_category_time_window(sample_report_df):
    """Проверяет отсечение трат строго за последние 3 месяца по конкретной категории."""
    df_res = spending_by_category(sample_report_df, "Супермаркеты", "2021-12-31 23:59:59")

    # С учетом доходов и расходов должно быть ровно 5 строк в этом временном окне
    assert len(df_res) == 5
    assert (df_res["Категория"] == "Супермаркеты").all()
    assert not (df_res["Сумма платежа"] == -400.00).any()

    # Чистим автоматически созданный декоратором файл в папке output
    output_dir = "output"
    generated_files = [f for f in os.listdir(output_dir) if f.startswith("report_spending_by_category_")]
    for f in generated_files:
        os.remove(os.path.join(output_dir, f))


# ==========================================
# 3. ТЕСТ ОТЧЕТА ТРАТ ПО ДНЯМ НЕДЕЛИ
# ==========================================
def test_spending_by_weekday_calculation(sample_report_df):
    """Проверяет расчет средних расходов по дням недели за 3 месяца."""
    df_res = spending_by_weekday(sample_report_df, "2021-12-31 23:59:59")

    assert "День недели" in df_res.columns
    assert "Средние траты" in df_res.columns

    result_dict = dict(zip(df_res["День недели"], df_res["Средние траты"]))

    assert result_dict["Friday"] == 100.00
    assert result_dict["Thursday"] == 200.00
    assert result_dict["Monday"] == 400.00
    assert result_dict["Sunday"] == 1000.00

    output_dir = "output"
    generated_files = [f for f in os.listdir(output_dir) if f.startswith("report_spending_by_weekday_")]
    for f in generated_files:
        os.remove(os.path.join(output_dir, f))
