import math
import matplotlib.pyplot as plt
import numpy as np
import material as mt
import criterion as cr
import pandas as pd

# Настройки лучей
from tensor import StressTensor

NUM_RAYS = 60  # количество лучей на 360 градусов
MAX_DIST = 10.0  # максимальная дальность луча
STEP = 0.1  # шаг движения вдоль луча

tensor_data = """
0.900000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
0.000000 0.399714 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
0.000000 0.000000 0.900000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 0.399994 0.000000 0.000000 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 0.000000 0.396589 0.000000 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 0.000000 0.000000 0.396613 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.544270 0.000000 0.000000
0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.400018 0.000000
0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.900000
                """
A_matrix = mt.load_tensor_from_string(tensor_data)
material = mt.Material(
    mu=-0.7,
    A_tensor=A_matrix,
    Rpx=0.3, Rpy=0.3, Rpz=0.15,
    Rcx=10.0, Rcy=10.0, Rcz=8.5
)
my_material = material


# Определение функции, возвращающей 1/0 для заданной точки.
# Здесь в качестве примера: 1 если точка находится внутри круга с центром (2,2) радиусом 1.5
# или внутри второго круга с центром (-1,1) радиусом 1.0.



def is_inside(x, y, alpha_deg=0):

    sigma_1=x
    sigma_2=y

    alpha = math.radians(alpha_deg)
    c = math.cos(alpha)
    s = math.sin(alpha)

    sigma_x = sigma_1 * c ** 2 + sigma_2 * s ** 2
    sigma_z = sigma_1 * s ** 2 + sigma_2 * c ** 2
    tau_xz = -(sigma_1 - sigma_2) * s * c

    stress_tensor = StressTensor(sigma_x, 0.0, sigma_z, 0.0, 0.0, tau_xz)
    f_shear, _, _ = cr.find_critical_plane_shear(stress_tensor, material, mode='2D_XZ')
    f_comp, _, _ = cr.find_critical_plane_compression(stress_tensor, material, mode='2D_XZ')
    f_ten, _, _ = cr.find_critical_plane_tensile(stress_tensor, material, mode='3D')
    overall_max_f = max(f_shear,f_comp,f_ten)
    # print(overall_max_f)
    return overall_max_f >= 0


# Сбор точек пересечения лучей с объектами
intersection_points = []

for i in range(NUM_RAYS):
    angle = 2 * math.pi * i / NUM_RAYS  # угол в радианах
    dx = math.cos(angle)
    dy = math.sin(angle)

    # Движение от начала координат (шаг начинаем с STEP, чтобы избежать точки (0,0))
    t = STEP
    found = False
    while t <= MAX_DIST:
        x = t * dx
        y = t * dy
        if is_inside(x, y):
            intersection_points.append((x, y))
            found = True
            break
        t += STEP

    # Если точка не найдена, можно ничего не добавлять или добавить None (по желанию)
    # В данном случае просто пропускаем.

# Визуализация
plt.figure(figsize=(8, 8))

# Рисуем сохранённые точки
if intersection_points:
    xs, ys = zip(*intersection_points)
    plt.scatter(xs, ys, c='red', s=30, label='Точки пересечения')



# Также можно нарисовать несколько лучей (каждый 4-й для наглядности)
for i in range(0, NUM_RAYS, max(1, NUM_RAYS // 20)):
    angle = 2 * math.pi * i / NUM_RAYS
    dx = math.cos(angle)
    dy = math.sin(angle)
    # Рисуем луч до максимальной дальности
    plt.plot([0, dx * MAX_DIST], [0, dy * MAX_DIST], color='gray', linewidth=0.5, alpha=0.5)

# Настройки графика
plt.axhline(0, color='black', linewidth=0.5)
plt.axvline(0, color='black', linewidth=0.5)
plt.grid(True, linestyle='--', alpha=0.7)
plt.axis('equal')
# plt.xlim(-4, 5)
# plt.ylim(-3, 5)
plt.title(f'Лучи из начала координат ({NUM_RAYS} лучей)')
plt.legend()
plt.show()

# --- ДОБАВЛЕННЫЙ БЛОК: СОХРАНЕНИЕ В EXCEL ---
if intersection_points:
    # 1. Создаем таблицу (DataFrame) из списка точек
    df = pd.DataFrame(intersection_points, columns=['sigma_1', 'sigma_2'])
    CURRENT_ALPHA_DEG=45
    excel_filename = "Точки_разрушения.xlsx"
    sheet_name = str(CURRENT_ALPHA_DEG)  # Называем лист по номеру угла

    # 2. Логика сохранения.
    # Используем ExcelWriter в режиме 'a' (append), чтобы листы не перезаписывали
    # друг друга, если вы будете запускать скрипт для разных углов.
    import os

    if os.path.exists(excel_filename):
        with pd.ExcelWriter(excel_filename, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)
    else:
        df.to_excel(excel_filename, sheet_name=sheet_name, index=False)

    print(f"Точки успешно сохранены в файл '{excel_filename}' на лист '{sheet_name}'")
else:
    print("Точки пересечения не найдены, сохранять нечего.")
# ---------------------------------------------