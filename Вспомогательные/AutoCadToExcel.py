import win32com.client
from pyautocad import Autocad


def export_points_to_excel():
    # 1. Подключаемся к активному сеансу AutoCAD
    try:
        acad = Autocad(create_if_not_exists=True)
        print(f"Подключено к чертежу: {acad.doc.Name}")
    except Exception as e:
        print("Ошибка подключения к AutoCAD. Убедитесь, что программа запущена.")
        return

    # 2. Собираем все точки из чертежа
    points_data = []

    # iter_objects('Point') ищет все объекты типа "Точка" в текущем пространстве
    for obj in acad.iter_objects('Point'):
        # obj.Coordinates возвращает кортеж (X, Y, Z)
        x = obj.Coordinates[0]
        y = obj.Coordinates[1]
        # Если вам нужен еще и Z, раскомментируйте строчку ниже и измените добавление в список
        # z = obj.Coordinates[2]

        points_data.append((x, y))

    if not points_data:
        print("В текущем чертеже не найдено ни одной точки (объект Point).")
        return

    print(f"Найдено точек в AutoCAD: {len(points_data)}")

    # 3. Подключаемся к активному сеансу Excel
    try:
        excel = win32com.client.GetActiveObject("Excel.Application")
    except Exception as e:
        print("Ошибка: Excel не запущен. Пожалуйста, откройте Excel и выберите ячейку.")
        return

    # 4. Записываем данные в Excel
    try:
        sheet = excel.ActiveSheet
        start_cell = excel.ActiveCell

        if not start_cell:
            print("Не удалось определить активную ячейку в Excel.")
            return

        start_row = start_cell.Row
        start_col = start_cell.Column

        # Вычисляем конечную строку и столбец для нашего массива данных
        end_row = start_row + len(points_data) - 1
        end_col = start_col + 1  # +1 потому что у нас 2 столбца: X и Y

        # Определяем диапазон (Range) в Excel, куда будем вставлять данные
        target_range = sheet.Range(
            sheet.Cells(start_row, start_col),
            sheet.Cells(end_row, end_col)
        )

        # Вставляем весь массив данных разом (это в десятки раз быстрее, чем по одной ячейке)
        target_range.Value = points_data

        print(f"Готово! Координаты успешно записаны, начиная с ячейки {start_cell.Address.replace('$', '')}")

    except Exception as e:
        print(f"Произошла ошибка при записи в Excel: {e}")


if __name__ == "__main__":
    export_points_to_excel()
