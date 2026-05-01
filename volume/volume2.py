import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from multiprocessing import Pool, cpu_count
from material import *
import pandas as pd

# Импортируем ваши классы и функции
from tensor import StressTensor
import material as mt
from criterion import (
    find_critical_plane_shear,
    find_critical_plane_tensile,
    find_critical_plane_compression
)


def is_point_safe(sigma1, sigma2, sigma3, material, mode='3D'):
    """Проверяет безопасность точки с ранним выходом, если разрушение уже найдено."""
    stress_matrix = np.array([[sigma1, 0.0, 0.0], [0.0, sigma2, 0.0], [0.0, 0.0, sigma3]])
    stress_tensor = StressTensor.from_matrix(stress_matrix)

    # Проверяем по очереди. Если критерий > 0, сразу возвращаем False
    max_f, _, _ = find_critical_plane_shear(stress_tensor, material, mode)
    if max_f > 0: return False

    max_f, _, _ = find_critical_plane_tensile(stress_tensor, material, mode)
    if max_f > 0: return False

    max_f, _, _ = find_critical_plane_compression(stress_tensor, material, mode)
    if max_f > 0: return False

    return True


def find_boundary_along_ray(args):
    """
    Ищет границу прочности вдоль заданного вектора направления с помощью бинарного поиска.
    """
    d1, d2, d3, max_radius, material, mode, tol = args

    # Проверяем, безопасен ли центр (0,0,0)
    if not is_point_safe(0, 0, 0, material, mode):
        return None  # Если центр разрушен, строить нечего

    # Проверяем дальний конец луча. Если он безопасен, поверхность не замкнута (уходит в бесконечность)
    if is_point_safe(max_radius * d1, max_radius * d2, max_radius * d3, material, mode):
        # Возвращаем точку на границе видимости
        return [max_radius * d1, max_radius * d2, max_radius * d3]

    # Бинарный поиск
    low = 0.0
    high = max_radius

    while (high - low) > tol:
        mid = (low + high) / 2.0
        if is_point_safe(mid * d1, mid * d2, mid * d3, material, mode):
            low = mid  # Точка безопасна, граница дальше
        else:
            high = mid  # Разрушение, граница ближе

    # low - последняя безопасная точка
    return [low * d1, low * d2, low * d3]


def plot_2d_envelope_fast(material, max_stress=500.0, num_rays=80, sigma3_fixed=0.0, mode='3D'):
    """
    Быстрое построение 2D сечения (лучевым методом).
    :param max_stress: Максимальный радиус поиска (предел графика).
    :param num_rays: Количество лучей (точек на границе). 100-200 обычно достаточно.
    """
    print(f"Расчет 2D границы (sigma3 = {sigma3_fixed}) лучевым методом...")

    angles = np.linspace(0, 2 * np.pi, num_rays)
    tasks = []

    for angle in angles:
        d1 = np.cos(angle)
        d2 = np.sin(angle)
        d3 = 0.0  # В 2D срезе мы ищем границу только в плоскости s1-s2

        # Для 2D среза при sigma3 != 0 нужно модифицировать логику луча,
        # но для sigma3=0 это работает идеально.
        # Для простоты считаем луч в плоскости s1, s2.
        tasks.append((d1, d2, d3, max_stress, material, mode, 0.5))

    # Многопроцессорность
    with Pool(cpu_count()) as p:
        results = p.map(find_boundary_along_ray, tasks)

    # Фильтруем None
    boundary_points = np.array([res for res in results if res is not None])

    if len(boundary_points) == 0:
        print("Не удалось найти границу.")
        return

    # Замыкаем контур для красоты линии
    boundary_points = np.vstack((boundary_points, boundary_points[0]))

    plt.figure(figsize=(8, 8))
    plt.plot(boundary_points[:, 0], boundary_points[:, 1], 'b-', linewidth=2, label='Поверхность текучести')
    plt.fill(boundary_points[:, 0], boundary_points[:, 1], 'blue', alpha=0.1)

    plt.axhline(0, color='black', linewidth=1)
    plt.axvline(0, color='black', linewidth=1)
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.xlabel('Главное напряжение $\sigma_1$')
    plt.ylabel('Главное напряжение $\sigma_2$')
    plt.title(f'Область прочности (Срез при $\sigma_3$ = {sigma3_fixed})')
    plt.legend()
    plt.axis('equal')
    plt.show()


def plot_3d_envelope_fast(material, max_stress=100.0, num_theta=60, num_phi=60, mode='3D'):
    """
    Быстрое построение 3D поверхности.
    :param num_theta: количество шагов по полярному углу.
    :param num_phi: количество шагов по азимутальному углу.
    """
    print(f"Расчет 3D границы... (Запуск на {cpu_count()} ядрах)")

    # Генерируем направления лучей (сферические координаты в пространстве напряжений)
    theta = np.linspace(0, np.pi, num_theta)
    phi = np.linspace(0, 2 * np.pi, num_phi)

    tasks = []
    for t in theta:
        for p in phi:
            d1 = np.sin(t) * np.cos(p)
            d2 = np.sin(t) * np.sin(p)
            d3 = np.cos(t)
            tasks.append((d1, d2, d3, max_stress, material, mode, 1.0))  # tol=1.0 для 3D достаточно

    with Pool(cpu_count()) as pool:
        results = pool.map(find_boundary_along_ray, tasks)

    boundary_points = np.array([res for res in results if res is not None])

    if len(boundary_points) == 0:
        print("Безопасная зона не найдена.")
        return

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')

    # Рисуем точки поверхности
    ax.scatter(boundary_points[:, 0], boundary_points[:, 1], boundary_points[:, 2],
               c='green', s=10, alpha=0.6)

    ax.set_xlabel('$\sigma_1$')
    ax.set_ylabel('$\sigma_2$')
    ax.set_zlabel('$\sigma_3$')
    ax.set_title('3D Поверхность прочности')

    # Устанавливаем одинаковый масштаб осей
    max_val = np.max(np.abs(boundary_points))
    ax.set_xlim([-max_val, max_val])
    ax.set_ylim([-max_val, max_val])
    ax.set_zlim([-max_val, max_val])

    excel_filename = "volCrit.xlsx"

    # ДОБАВЛЕНО: Сохранение в Excel
    if excel_filename:
        df = pd.DataFrame(boundary_points, columns=['Sigma_1', 'Sigma_2', 'Sigma_3'])
        df.to_excel(excel_filename, index=False)
        print(f"Данные 3D поверхности (всего {len(boundary_points)} точек) сохранены в файл: {excel_filename}")

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')

    ax.scatter(boundary_points[:, 0], boundary_points[:, 1], boundary_points[:, 2],
               c='green', s=10, alpha=0.6)

    ax.set_xlabel('$\sigma_1$')
    ax.set_ylabel('$\sigma_2$')
    ax.set_zlabel('$\sigma_3$')
    ax.set_title('3D Поверхность прочности')

    max_val = np.max(np.abs(boundary_points))
    ax.set_xlim([-max_val, max_val])
    ax.set_ylim([-max_val, max_val])
    ax.set_zlim([-max_val, max_val])

    plt.show()


if __name__ == "__main__":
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

    A_matrix = load_tensor_from_string(tensor_data)

    material = Material(
        mu=-0.7,
        A_tensor=A_matrix,
        Rpx=1.0, Rpy=1.0, Rpz=1.0,
        Rcx=6.0, Rcy=6.0, Rcz=5.0
    )
    # 1. Задаем диапазон напряжений: от -50 (сжатие) до 50 (растяжение)
    stress_range = (-10.0, 1.5)

    # 2. Задаем шаг сетки (чем меньше шаг, тем точнее график, но дольше расчет)
    # step_2d = 2.0
    step_3d = 0.50

    # 4. Строим 3D график
    plot_3d_envelope_fast(material)
