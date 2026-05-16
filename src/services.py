import json
import logging
import re
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd

# Настройка логирования
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)


def get_profitable_categories(data: List[Dict[str, Any]], year: int, month: int) -> str:
    """Анализирует выгодность категорий повышенного кешбэка за указанный год и месяц.

    Использует элементы функционального программирования.
    Возвращает JSON с анализом потенциального заработка кешбэка.
    """
    logger.info(f"Запуск анализа выгодных категорий за {month:02d}.{year}")

    if not data:
        logger.warning("Для анализа предоставлен пустой список транзакций.")
        return json.dumps({}, ensure_ascii=False)

    # Функциональная фильтрация: отбираем только расходы за нужный год и месяц
    target_transactions = list(filter(
        lambda t: (
                t.get("Дата операции") is not None and
                isinstance(t["Дата операции"], (datetime, pd.Timestamp)) and
                t["Дата операции"].year == year and
                t["Дата операции"].month == month and
                t.get("Сумма платежа", 0) < 0
        ),
        data
    ))

    # Рассчитываем потенциальный кешбэк по категориям (1 рубль на каждые 100 рублей расходов)
    category_cashback: Dict[str, float] = {}
    for t in target_transactions:
        category = t.get("Категория", "Неизвестно")
        if not category or pd.isna(category):
            category = "Неизвестно"

        abs_spent = abs(t.get("Сумма платежа", 0))
        cashback = (abs_spent // 100) * 1

        category_cashback[category] = category_cashback.get(category, 0.0) + cashback

    # Сортируем категории по убыванию кешбэка
    sorted_categories = dict(
        sorted(category_cashback.items(), key=lambda item: item, reverse=True)
    )

    logger.info("Анализ категорий повышенного кешбэка успешно завершен.")
    return json.dumps(sorted_categories, ensure_ascii=False, indent=2)


def search_by_phone_number(data: List[Dict[str, Any]]) -> str:
    """Возвращает JSON со всеми транзакциями, содержащими в описании мобильные номера.

    Поддерживает любые форматы записи номеров за счет предварительной нормализации текста.
    """
    logger.info("Запуск поиска транзакций по телефонным номерам.")

    # Исправленный паттерн: ищет +79 или 89, после которых идут ровно 8 цифр
    # (Итого 10 цифр самого номера: 9 + 8 = 10 цифр)
    clean_phone_pattern = re.compile(r'(?:\+79|89)\d{8}')

    result = []
    for t in data:
        description = t.get("Описание")
        if description is None:
            continue

        # Нормализация: убираем пробелы, скобки и дефисы
        normalized_description = re.sub(r'[\s\(\)\-]', '', str(description))

        # Ищем паттерн телефона в очищенной строке
        if bool(clean_phone_pattern.search(normalized_description)):
            dt = t.get("Дата операции")
            date_str = dt.strftime("%d.%m.%Y %H:%M:%S") if isinstance(dt, (datetime, pd.Timestamp)) else str(dt)

            result.append({
                "date": date_str,
                "amount": float(t.get("Сумма платежа", 0)),
                "category": str(t.get("Категория", "")),
                "description": str(description)
            })

    logger.info(f"Поиск по телефонам завершен. Найдено транзакций: {len(result)}")
    return json.dumps(result, ensure_ascii=False, indent=2)


def search_p2p_transfers(data: List[Dict[str, Any]]) -> str:
    """Возвращает JSON со всеми транзакциями переводов физическим лицам.

    Критерии: Категория строго равна 'Переводы', в описании есть Имя и Первая буква фамилии с точкой (Шаблон: Имя Ф.).
    """
    logger.info("Запуск поиска переводов физическим лицам.")

    # Регулярное выражение для поиска Имени и Инициала фамилии (например: Валерий А., Константин Л.)
    p2p_pattern = re.compile(r'[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.')

    # Функциональная фильтрация: Категория 'Переводы' + совпадение регулярного выражения
    matched_transactions = list(filter(
        lambda t: (
                t.get("Категория") == "Переводы" and
                t.get("Описание") is not None and
                bool(p2p_pattern.search(str(t["Описание"])))
        ),
        data
    ))

    # Формируем структуру ответа
    result = []
    for t in matched_transactions:
        dt = t.get("Дата операции")
        date_str = dt.strftime("%d.%m.%Y %H:%M:%S") if isinstance(dt, (datetime, pd.Timestamp)) else str(dt)
        result.append({
            "date": date_str,
            "amount": float(t.get("Сумма платежа", 0)),
            "category": str(t.get("Категория", "")),
            "description": str(t.get("Описание", ""))
        })

    logger.info(f"Поиск p2p переводов завершен. Найдено транзакций: {len(result)}")
    return json.dumps(result, ensure_ascii=False, indent=2)
