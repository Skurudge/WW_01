import json
from datetime import datetime
from unittest.mock import patch
import pandas as pd
import pytest
from src.views import get_greeting, get_currency_rates, get_stock_prices, main_page_view


# ==========================================
# 1. ТЕСТЫ ПРИВЕТСТВИЙ (ПО ИНТЕРВАЛАМ ИЗ ЧЕК-ЛИСТА)
# ==========================================
@pytest.mark.parametrize(
    "hour, expected_greeting",
    [
        (6, "Доброе утро"),
        (9, "Доброе утро"),
        (11, "Доброе утро"),
        (12, "Добрый день"),
        (15, "Добрый день"),
        (17, "Добрый день"),
        (18, "Добрый вечер"),
        (20, "Добрый вечер"),
        (22, "Добрый вечер"),
        (23, "Доброй ночи"),
        (1, "Доброй ночи"),
        (5, "Доброй ночи"),
    ],
)
def test_get_greeting_intervals(hour, expected_greeting):
    """Проверяет строгое соответствие приветствия часовым интервалам."""
    dt = datetime(2021, 12, 31, hour, 0, 0)
    assert get_greeting(dt) == expected_greeting


# ==========================================
# 2. ТЕСТЫ РАБОТЫ ВНЕШНИХ API (КУРСЫ И АКЦИИ)
# ==========================================
@patch("requests.get")
def test_get_currency_rates_success(mock_get):
    """Проверяет успешный парсинг данных из API валют."""
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {
        "rates": {"RUB": 75.0, "EUR": 0.92}
    }

    result = get_currency_rates(["USD", "EUR"])
    assert len(result) == 2
    assert result[0]["currency"] == "USD"
    assert isinstance(result[0]["rate"], float)


@patch("requests.get")
def test_get_currency_rates_failure(mock_get):
    """Проверяет выдачу дефолтных курсов float > 0 при ошибке сети/API."""
    mock_get.side_effect = Exception("Ошибка подключения")
    result = get_currency_rates(["USD", "EUR"])

    assert len(result) == 2
    assert result[0]["rate"] == 78.50
    assert result[1]["rate"] == 86.20


@patch("requests.get")
def test_get_stock_prices_success(mock_get):
    """Проверяет успешное получение стоимости акций с ММВБ."""
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {
        "marketdata": {
            "columns": ["LAST", "LEGALCLOSEPRICE"],
            "data": [312.40, 311.00]
        }
    }

    result = get_stock_prices(["SBER"])
    assert len(result) == 1
    assert result[0]["stock"] == "SBER"
    assert result[0]["price"] == 312.40


@patch("requests.get")
def test_get_stock_prices_failure(mock_get):
    """Проверяет выдачу дефолтной цены float > 0 при падении API акций."""
    mock_get.side_effect = Exception("ММВБ Лимит")
    result = get_stock_prices(["SBER"])

    assert len(result) == 1
    assert result[0]["stock"] == "SBER"
    assert result[0]["price"] == 312.40


# ==========================================
# 3. КОМПЛЕКСНЫЙ ТЕСТ ГЛАВНОЙ СТРАНИЦЫ (БИЗНЕС-ЛОГИКА)
# ==========================================
@pytest.fixture
def sample_transactions_df():
    """Фикстура, создающая чистый тестовый DataFrame с транзакциями."""
    data = [
        {"Дата операции": pd.to_datetime("2021-12-31 01:23:42"), "Номер карты": "5091", "Сумма платежа": -564.00,
         "Категория": "Супермаркеты", "Описание": "Ozon.ru"},
        {"Дата операции": pd.to_datetime("2021-12-30 22:22:03"), "Номер карты": None, "Сумма платежа": -20000.00,
         "Категория": "Переводы", "Описание": "Константин Л."},
        {"Дата операции": pd.to_datetime("2021-12-30 19:18:22"), "Номер карты": "5091", "Сумма платежа": -7.07,
         "Категория": "Каршеринг", "Описание": "Ситидрайв"},
        {"Дата операции": pd.to_datetime("2021-12-25 12:00:00"), "Номер карты": "5091", "Сумма платежа": -100.00,
         "Категория": "Фастфуд", "Описание": "Макдоналдс"},
        {"Дата операции": pd.to_datetime("2021-12-24 10:00:00"), "Номер карты": "5091", "Сумма платежа": -50.00,
         "Категория": "Аптеки", "Описание": "Ригла"},
        {"Дата операции": pd.to_datetime("2021-12-15 09:00:00"), "Номер карты": "5091", "Сумма платежа": 5000.00,
         "Категория": "Пополнения", "Описание": "Зарплата"},
        {"Дата операции": pd.to_datetime("2021-11-30 15:00:00"), "Номер карты": "5091", "Сумма платежа": -1000.00,
         "Категория": "Одежда", "Описание": "Zara"},
    ]
    return pd.DataFrame(data)


def test_main_page_view_structure_and_logic(sample_transactions_df):
    """Тестирует агрегацию данных, расчеты кешбэка, лимиты и структуру JSON на Главной."""
    # Передаем пустые моки для API, чтобы проверилась чистая структура
    with patch("src.views.get_currency_rates") as mock_cur, patch("src.views.get_stock_prices") as mock_stock:
        mock_cur.return_value = [{"currency": "USD", "rate": 75.0}]
        mock_stock.return_value = [{"stock": "SBER", "price": 312.40}]

        json_result = main_page_view(sample_transactions_df, "2021-12-31 23:59:59")
        response = json.loads(json_result)

    # Проверка блоков верхнего уровня
    assert "greeting" in response
    assert "cards" in response
    assert "top_transactions" in response
    assert "analytics" in response
    assert "currency_rates" in response
    assert "stock_prices" in response

    # Проверка приветствия
    assert response["greeting"] == "Доброй ночи"

    # Проверка расчетов по карте
    cards = response["cards"]
    assert len(cards) == 1
    assert cards[0]["last_digits"] == "5091"
    assert cards[0]["total_spent"] == 721.07
    assert cards[0]["cashback"] == 7.0

    # Проверка ровно 5 транзакций
    assert len(response["top_transactions"]) == 5
    assert response["top_transactions"][0]["amount"] == -20000.00

    # Проверка аналитики
    analytics = response["analytics"]
    assert analytics["total_expenses"] == 20721
    assert analytics["total_income"] == 5000

    # Проверка спецкатегорий
    categories = analytics["categories"]
    assert "Переводы" in categories
    assert categories["Переводы"] == 20000


def test_main_page_view_empty_dataframe():
    """Проверяет поведение системы при передаче абсолютно пустых данных."""
    empty_df = pd.DataFrame()
    json_result = main_page_view(empty_df, "2021-12-31 12:00:00")
    response = json.loads(json_result)

    cards = response["cards"]
    assert cards[0]["last_digits"] == "0000"
    assert response["analytics"]["total_expenses"] == 0
    assert response["top_transactions"] == []

