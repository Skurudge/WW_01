import os
import pandas as pd


def load_transactions(file_path: str = "data/operations.csv") -> pd.DataFrame:
    """Загружает транзакции из CSV-файла и проводит предобработку данных."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Файл не найден по пути: {file_path}")

    # Считываем CSV. Используем decimal=',' для автоматической конвертации в float
    df = pd.read_csv(file_path, decimal=",", keep_default_na=True)

    # Исправлено согласно Pandas4Warning: явно указываем "object" и "string"
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip().str.replace('"', "")

    # Возвращаем родные NaN для пустых ячеек
    df = df.replace({"nan": None, "None": None, "": None})

    # Приводим даты к формату datetime для точной фильтрации
    if "Дата операции" in df.columns:
        df["Дата операции"] = pd.to_datetime(
            df["Дата операции"], format="%d.%m.%Y %H:%M:%S", errors="coerce"
        )

    if "Дата платежа" in df.columns:
        df["Дата платежа"] = pd.to_datetime(
            df["Дата платежа"], format="%d.%m.%Y", errors="coerce"
        )

    # Принудительно конвертируем числовые колонки
    numeric_cols = [
        "Сумма операции",
        "Сумма платежа",
        "Кешбэк",
        "Бонусы (включая кешбэк)",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    # Очищаем номера карт
    if "Номер карты" in df.columns:
        df["Номер карты"] = df["Номер карты"].apply(
            lambda x: str(x).replace("*", "") if x and pd.notna(x) else None
        )

    return df
