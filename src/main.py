import json
import os
import sys
from datetime import datetime

# Добавляем корневую директорию в пути поиска
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import load_transactions
from src.views import main_page_view
from src.services import get_profitable_categories, search_by_phone_number, search_p2p_transfers
from src.reports import spending_by_category, spending_by_weekday


def run_pipeline():
    print("🚀 Запуск аналитического конвейера на реальных данных...")

    csv_path = "data/operations.csv"
    if not os.path.exists(csv_path):
        print(f"❌ Ошибка: Файл транзакций не найден по пути {csv_path}")
        return

    df = load_transactions(csv_path)
    print(f"📊 Успешно загружено транзакций: {len(df)}")

    # Создаем папку для результатов
    os.makedirs("output", exist_ok=True)

    # Определяем точку анализа (максимальную дату в файле)
    max_date_in_file = df["Дата операции"].max()
    target_date_str = max_date_in_file.strftime("%Y-%m-%d %H:%M:%S")
    print(f"📅 Точка анализа по файлу: {target_date_str}")

    # Генерируем временную метку текущего запуска программы для уникальности имен файлов
    run_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # ==========================================
    # ИСПОЛНЕНИЕ БЛОКА №1: ВЕБ-СТРАНИЦЫ
    # ==========================================
    print("\n🎬 Формирование Главной страницы...")
    main_page_json = main_page_view(df, target_date_str)

    main_page_path = f"output/main_page_response_{run_timestamp}.json"
    with open(main_page_path, "w", encoding="utf-8") as f:
        f.write(main_page_json)
    print(f"✅ Результат Главной страницы сохранен в: {main_page_path}")

    # ==========================================
    # ИСПОЛНЕНИЕ БЛОКА №2: СЕРВИСЫ
    # ==========================================
    print("\n⚙️ Запуск функциональных сервисов...")
    dict_data = df.to_dict(orient="records")

    # Сервис 1: Выгодные категории кешбэка
    year, month = max_date_in_file.year, max_date_in_file.month
    cashback_json = get_profitable_categories(dict_data, year, month)
    with open(f"output/service_profitable_categories_{run_timestamp}.json", "w", encoding="utf-8") as f:
        f.write(cashback_json)

    # Сервис 2: Поиск мобильных номеров
    phones_json = search_by_phone_number(dict_data)
    with open(f"output/service_search_phones_{run_timestamp}.json", "w", encoding="utf-8") as f:
        f.write(phones_json)

    # Сервис 3: Поиск p2p переводов
    p2p_json = search_p2p_transfers(dict_data)
    with open(f"output/service_search_p2p_{run_timestamp}.json", "w", encoding="utf-8") as f:
        f.write(p2p_json)

    print(f"✅ Результаты сервисов сохранены с меткой времени: _{run_timestamp}.json")

    # ==========================================
    # ИСПОЛНЕНИЕ БЛОКА №3: ОТЧЕТЫ (ДЕКОРАТОР ИСПОЛЬЗУЕТ СВОЙ ТАЙМСТЕМП)
    # ==========================================
    print("\n📈 Генерация аналитических отчетов...")
    spending_by_category(df, "Супермаркеты", target_date_str)
    spending_by_weekday(df, target_date_str)

    print("\n🎉 Все этапы успешно завершены! Загляните в папку 'output/'.")


if __name__ == "__main__":
    run_pipeline()

