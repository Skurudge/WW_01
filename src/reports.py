import functools
import json
import logging
import os
from datetime import datetime
from typing import Optional, Callable, Any
import pandas as pd

# Настройка логирования
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)


def file_writer_decorator(filename_or_func: Any = None) -> Callable:
    """Декоратор для записи результата работы функции-отчета в папку output."""

    def actual_decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> pd.DataFrame:
            df_result = func(*args, **kwargs)

            # Гарантируем наличие папки output
            os.makedirs("output", exist_ok=True)

            if isinstance(filename_or_func, str):
                output_file = os.path.join("output", filename_or_func)
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = os.path.join("output", f"report_{func.__name__}_{timestamp}.json")

            try:
                # Безопасно копируем DataFrame и приводим даты к строкам перед дампом в JSON
                df_to_save = df_result.copy()
                for col in df_to_save.columns:
                    if pd.api.types.is_datetime64_any_dtype(df_to_save[col]):
                        df_to_save[col] = df_to_save[col].dt.strftime("%Y-%m-%d %H:%M:%S")

                # to_dict сохраняет нативные numpy типы чисел, превращаем структуру в чистый JSON-текст
                report_data = df_to_save.to_dict(orient="records")

                # Дополнительно очищаем данные от numpy типов для стабильности встроенного json
                cleaned_report_data = json.loads(pd.Series([report_data]).to_json(orient="records"))[0]

                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(cleaned_report_data, f, ensure_ascii=False, indent=2)
                logger.info(f"Отчет функции '{func.__name__}' успешно сохранен: {output_file}")
            except Exception as e:
                logger.error(f"Ошибка при сохранении отчета в файл {output_file}: {e}")

            return df_result

        return wrapper

    if callable(filename_or_func):
        return actual_decorator(filename_or_func)

    return actual_decorator


@file_writer_decorator
def spending_by_category(transactions: pd.DataFrame,
                         category: str,
                         date: Optional[str] = None) -> pd.DataFrame:
    """Возвращает транзакции по заданной категории за последние три месяца от переданной даты."""
    logger.info(f"Формирование отчета по категории '{category}'")

    if transactions.empty:
        logger.warning("Для отчета передан пустой DataFrame.")
        return pd.DataFrame()

    if date is None:
        target_date = datetime.now()
    else:
        target_date = datetime.strptime(date, "%Y-%m-%d %H:%M:%S")

    start_date = target_date - pd.DateOffset(months=3)

    mask = (
            (transactions["Дата операции"] >= start_date) &
            (transactions["Дата операции"] <= target_date) &
            (transactions["Категория"] == category)
    )
    filtered_df = transactions[mask].copy()

    logger.info(f"Отчет по категории успешно сформирован. Найдено строк: {len(filtered_df)}")
    return filtered_df


@file_writer_decorator
def spending_by_weekday(transactions: pd.DataFrame,
                        date: Optional[str] = None) -> pd.DataFrame:
    """Возвращает средние траты в каждый из дней недели за последние три месяца от переданной даты."""
    logger.info("Формирование отчета средних трат по дням недели")

    if transactions.empty:
        logger.warning("Для отчета передан пустой DataFrame.")
        return pd.DataFrame(columns=["День недели", "Средние траты"])

    if date is None:
        target_date = datetime.now()
    else:
        target_date = datetime.strptime(date, "%Y-%m-%d %H:%M:%S")

    start_date = target_date - pd.DateOffset(months=3)

    mask = (
            (transactions["Дата операции"] >= start_date) &
            (transactions["Дата операции"] <= target_date) &
            (transactions["Сумма платежа"] < 0)
    )
    filtered_df = transactions[mask].copy()

    if filtered_df.empty:
        logger.warning("За указанный трехмесячный период расходы отсутствуют.")
        return pd.DataFrame(columns=["День недели", "Средние траты"])

    filtered_df["abs_payment"] = filtered_df["Сумма платежа"].abs()
    filtered_df["День недели"] = filtered_df["Дата операции"].dt.day_name()

    weekday_means = filtered_df.groupby("День недели")["abs_payment"].mean().reset_index()
    weekday_means.columns = ["День недели", "Средние траты"]
    weekday_means["Средние траты"] = weekday_means["Средние тратs"].round(2) if "Средние тратs" in weekday_means else \
    weekday_means["Средние траты"].round(2)

    logger.info("Отчет по дням недели успешно сформирован.")
    return weekday_means
