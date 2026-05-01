import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from material import *

# Импортируем ваши классы и функции
from tensor import StressTensor
import material as mt
from criterion import (
    find_critical_plane_shear,
    find_critical_plane_tensile,
    find_critical_plane_compression
)


def is_point_safe(sigma1, sigma2, sigma3, material, mode='3D'):
    """
    Проверяет конкретное напряженное состояние на прочность по всем трем критериям.
    Возвращает True, если точка безопасна (критерии <= 0), иначе False.
    """
    # Предполагается, что StressTensor инициализируется матрицей 3x3.
    # Так как мы работаем в пространстве главных напряжений, матрица диагональная.
    stress_matrix = np.array([
        [sigma1, 0.0, 0.0],
        [0.0, sigma2, 0.0],
        [0.0, 0.0, sigma3]
    ])

    # Инициализация тензора (скорректируйте, если конструктор StressTensor отличается)
    stress_tensor = StressTensor.from_matrix(stress_matrix)


    # 1. Проверка на срез
    max_f_shear, _, _ = find_critical_plane_shear(stress_tensor, material, mode)
    if max_f_shear > 0:
        return False

    # 2. Проверка на растяжение
    max_f_tensile, _, _ = find_critical_plane_tensile(stress_tensor, material, mode)
    if max_f_tensile > 0:
        return False

    # 3. Проверка на сжатие
    max_f_compression, _, _ = find_critical_plane_compression(stress_tensor, material, mode)
    if max_f_compression > 0:
        return False

    # Если ни один критерий не превысил 0, точка безопасна
    return True




def plot_3d_envelope(material, sigma_range, step, mode='3D'):
    """
    Строит 3D область прочности в пространстве главных напряжений (sigma1, sigma2, sigma3).
    ВНИМАНИЕ: При мелком шаге расчет может занять много времени!
    """
    print("Расчет 3D области прочности... (это может занять время)")

    safe_points = []

    vals = np.arange(sigma_range[0], sigma_range[1] + step, step)
    total_points = len(vals) ** 3
    current_point = 0

    for s1 in vals:
        for s2 in vals:
            for s3 in vals:
                current_point += 1
                if current_point % 500 == 0:
                    print(f"Прогресс: {current_point}/{total_points}")

                if is_point_safe(s1, s2, s3, material, mode):
                    safe_points.append([s1, s2, s3])

    safe_points = np.array(safe_points)

    if len(safe_points) == 0:
        print("В заданном диапазоне безопасных точек не найдено!")
        return

    # Отрисовка
    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')

    ax.scatter(safe_points[:, 0], safe_points[:, 1], safe_points[:, 2],
               c='green', s=5, alpha=0.3)

    ax.set_xlabel('$\sigma_1$')
    ax.set_ylabel('$\sigma_2$')
    ax.set_zlabel('$\sigma_3$')
    ax.set_title('3D Область прочности')

    plt.show()


# ==========================================
# Пример использования
# ==========================================
if __name__ == "__main__":
    # Замените этот блок на реальную инициализацию вашего материала
    # material = mt.Material(mu=0.5, Rpx=10, ... )

    # Пример использования (закомментирован, так как нужны реальные объекты):
    """
    # 1. Задаем диапазон напряжений: от -50 (сжатие) до 50 (растяжение)
    stress_range = (-50.0, 50.0)

    # 2. Задаем шаг сетки (чем меньше шаг, тем точнее график, но дольше расчет)
    step_2d = 2.0
    step_3d = 5.0

    # 3. Строим 2D график (Плоское напряженное состояние, sigma3 = 0)
    plot_2d_envelope(material, stress_range, step_2d, sigma3_fixed=0.0)

    # 4. Строим 3D график
    plot_3d_envelope(material, stress_range, step_3d)
    """

    tensor_data = """
0.293403 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
0.000000 0.202500 -0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
0.000000 -0.000000 0.202500 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 0.202500 0.000000 -0.000000 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 0.000000 0.293403 0.000000 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 -0.000000 0.000000 0.202500 0.000000 0.000000 0.000000
0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.525625 -0.000000 0.000000
0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 -0.000000 0.525625 0.000000
0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.293403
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
    plot_3d_envelope(material, stress_range, step_3d)
