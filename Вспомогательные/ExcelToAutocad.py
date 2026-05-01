import win32com.client
from pyautocad import Autocad, APoint


def draw_points_from_excel() -> object:
    # 1. Подключаемся к активному сеансу AutoCAD
    try:
        acad = Autocad(create_if_not_exists=True)
        print(f"Подключено к чертежу: {acad.doc.Name}")
    except Exception as e:
        print("Ошибка подключения к AutoCAD. Убедитесь, что программа запущена.")
        return

    # 2. Подключаемся к активному сеансу Excel
    try:
        # GetActiveObject берет уже открытый процесс Excel
        excel = win32com.client.GetActiveObject("Excel.Application")
    except Exception as e:
        print("Ошибка: Excel не запущен. Пожалуйста, откройте Excel и выделите ячейки.")
        return

    # 3. Получаем выделенный диапазон
    selection = excel.Selection
    if not selection:
        print("Ошибка: Нет выделенных ячеек в Excel.")
        return

    # Получаем значения (возвращается кортеж кортежей)
    values = selection.Value

    if not values:
        print("Ошибка: Выделенный диапазон пуст.")
        return

    # Если выделена только одна строка (одна пара/тройка координат),
    # Excel вернет плоский кортеж, оборачиваем его в список для единообразия
    if not isinstance(values[0], (list, tuple)):
        values = [values]

    points_created = 0

    # 4. Перебираем строки и строим точки
    for row in values:
        try:
            # Убеждаемся, что в выделении есть хотя бы 2 столбца (X и Y)
            if len(row) >= 2:
                # Проверяем, что ячейки X и Y не пустые
                if row[0] is not None and row[1] is not None:
                    # Преобразуем значения в числа (float)
                    x = float(row[0])
                    y = float(row[1])

                    # По умолчанию Z = 0
                    z = 0.0

                    # Если есть 3-й столбец и ячейка не пустая, берем Z оттуда
                    if len(row) >= 3 and row[2] is not None:
                        z = float(row[2])

                    # Создаем точку в модели AutoCAD (координаты X, Y, Z)
                    acad.model.AddPoint(APoint(x, y, z))
                    points_created += 1

        except (ValueError, TypeError):
            # Если в ячейках текст (например, заголовки столбцов "X", "Y", "Z"),
            # скрипт просто пропустит эту строку и пойдет дальше
            continue

    print(f"Готово! Успешно построено точек: {points_created}")


if __name__ == "__main__":
    draw_points_from_excel()
