import math
import numpy as np
import matplotlib.pyplot as plt

# Импортируем ваши классы и модуль с критериями
from tensor import StressTensor
import material as mt
import criterion as cr  # <-- Импортируем ваш модуль с функциями

# =====================================================================
# НАЧАЛО ИСПРАВЛЕНИЯ (Monkey Patching)
# Перехватываем функцию get_normal_vector, чтобы исправить баг внутри criterion.py
original_get_normal_vector = cr.get_normal_vector

def patched_get_normal_vector(params, mode):
    # Если params пришло как одно число (например, от minimize_scalar),
    # превращаем его в массив [theta, phi], где phi = 0 (что соответствует плоскости XZ)
    if np.isscalar(params):
        params = [params, 0.0]
    # Вызываем оригинальную функцию с уже правильными данными
    return original_get_normal_vector(params, mode)

# Подменяем функцию в загруженном модуле
cr.get_normal_vector = patched_get_normal_vector
# КОНЕЦ ИСПРАВЛЕНИЯ
# =====================================================================

# Настройки лучей
NUM_RAYS = 120  # количество лучей на 360 градусов
MAX_DIST = 100.0  # максимальная дальность в МПа (может потребоваться увеличить)
STEP = 0.5  # шаг движения вдоль луча (в МПа)


def is_failed(sigma_1, sigma_2, alpha_deg, material_obj):
    """
    Проверяет, разрушается ли материал при заданных главных напряжениях sigma_1 и sigma_2
    и угле наклона осей анизотропии alpha_deg.
    """
    # 1. Перевод угла в радианы
    alpha = math.radians(alpha_deg)

    # 2. Трансформация из главных осей в оси материала (плоскость XZ)
    c = math.cos(alpha)
    s = math.sin(alpha)

    sigma_x = sigma_1 * c ** 2 + sigma_2 * s ** 2
    sigma_z = sigma_1 * s ** 2 + sigma_2 * c ** 2
    tau_xz = -(sigma_1 - sigma_2) * s * c

    # 3. Инициализация тензора (предполагаем формат [sx, sy, sz, txy, tyz, txz])
    stress_tensor = StressTensor(sigma_x, 0.0, sigma_z, 0.0, 0.0, tau_xz)

    # 4. Проверка критериев из вашего модуля criterion.py
    f_shear, _, _ = cr.find_critical_plane_shear(stress_tensor, material_obj, mode='2D_XZ')
    # f_ten, _, _ = cr.find_critical_plane_tensile(stress_tensor, material_obj, mode='2D_XZ')
    f_ten=-1
    f_comp, _, _ = cr.find_critical_plane_compression(stress_tensor, material_obj, mode='2D_XZ')

    # Разрушение происходит, если максимальное значение функции >= 0
    overall_max_f = max(f_shear, f_ten, f_comp)
    return overall_max_f >= 0


def plot_envelopes():
    # Инициализируем материал
    tensor_data = """
        1.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
        0.000000 1.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
        0.000000 0.000000 1.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
        0.000000 0.000000 0.000000 1.000000 0.000000 0.000000 0.000000 0.000000 0.000000
        0.000000 0.000000 0.000000 0.000000 1.000000 0.000000 0.000000 0.000000 0.000000
        0.000000 0.000000 0.000000 0.000000 0.000000 1.000000 0.000000 0.000000 0.000000
        0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 1.000000 0.000000 0.000000
        0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 1.000000 0.000000
        0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000 1.000000
                """
    A_matrix = mt.load_tensor_from_string(tensor_data)
    material = mt.Material(
        mu=0.5,
        A_tensor=A_matrix,
        Rpx=10.0, Rpy=10.0, Rpz=10.0,
        Rcx=60.0, Rcy=60.0, Rcz=50.0
    )
    my_material = material

    # Углы анизотропии по ТЗ
    angles_deg = [0, 22.5, 45, 67.5, 90]
    colors = ['blue', 'green', 'red', 'purple', 'orange']

    plt.figure(figsize=(10, 8))

    # Проходим по каждому углу
    for idx, alpha in enumerate(angles_deg):
        intersection_points = []
        print(f"Расчет кривой для угла анизотропии {alpha}°...")

        # Пускаем лучи
        for i in range(NUM_RAYS):
            ray_angle = 2 * math.pi * i / NUM_RAYS
            dx = math.cos(ray_angle)
            dy = math.sin(ray_angle)

            t = STEP
            found = False
            while t <= MAX_DIST:
                sigma_1 = t * dx
                sigma_2 = t * dy

                if is_failed(sigma_1, sigma_2, alpha, my_material):
                    intersection_points.append((sigma_1, sigma_2))
                    found = True
                    break
                t += STEP

            if not found:
                pass # print(f"  [!] Луч {math.degrees(ray_angle):.1f}° не пересек границу (увеличьте MAX_DIST)")

        # Замыкаем кривую для отрисовки
        if intersection_points:
            intersection_points.append(intersection_points[0])
            s1_vals, s2_vals = zip(*intersection_points)
            plt.plot(s1_vals, s2_vals, color=colors[idx], linewidth=2, label=f'$\\alpha = {alpha}^\\circ$')

    # Настройки графика
    plt.axhline(0, color='black', linewidth=1)
    plt.axvline(0, color='black', linewidth=1)
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.axis('equal')

    plt.xlabel('Главное напряжение $\\sigma_1$ (МПа)', fontsize=12)
    plt.ylabel('Главное напряжение $\\sigma_2$ (МПа)', fontsize=12)
    plt.title('Предельные поверхности при разных углах анизотропии', fontsize=14)
    plt.legend()
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    plot_envelopes()
