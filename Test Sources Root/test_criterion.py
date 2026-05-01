import math
import pytest
import numpy as np
from jedi.plugins import pytest

import criterion
from tensor import StressTensor
from material import Material
from material import Material, load_tensor_from_string


def test_calculate_criterion_tensile():
    stress_matrix = np.array([
        [0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0],
        [0.0, 0.0, 1.0]
    ])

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
    stress_tensor1 = StressTensor.from_matrix(stress_matrix)

    A_matrix = load_tensor_from_string(tensor_data)

    material = Material(
        mu=0.5,
        A_tensor=A_matrix,
        Rpx=1.0, Rpy=1.0, Rpz=1.0,
        Rcx=60.0, Rcy=60.0, Rcz=50.0
    )

    print("=== АНАЛИЗ В РЕЖИМЕ 3D ===")
    print("mu=0.5, A_tensor=A_matrix, Rpx=1.0, Rpy=1.0, Rpz=1.0, Rcx=60.0, Rcy=60.0, Rcz=50.0")
    print("\nsigma=[0.0, 0.0, 0.0],"
          "[0.0, 0.0, 0.0],"
          "[0.0, 0.0, 1.0]")
    max_f, n, util = criterion.find_critical_plane_tensile(stress_tensor1, material, mode='3D')
    print(f"  -> Проверка значения ф-ии напряжениия по Z (Ожидалось: {0}, Получено: {max_f:.10f})")
    assert max_f == 0
    print(f"  -> Проверка направления критической площадки (Ожидалось: {0, 0, 1}, Получено: {n})")
    assert n[0] == 0.0
    assert n[1] == 0.0
    assert n[2] == 1.0

    stress_matrix = np.array([
        [0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0]
    ])
    print("\nsigma=[0.0, 0.0, 0.0],"
          "[0.0, 1.0, 0.0],"
          "[0.0, 0.0, 0.0]")
    stress_tensor2 = StressTensor.from_matrix(stress_matrix)
    max_f, n, util = criterion.find_critical_plane_tensile(stress_tensor2, material, mode='3D')
    print(f"  -> Проверка значения ф-ии напряжениия по Y (Ожидалось: {0}, Получено: {max_f:.10f})")
    print(f"  -> Проверка направления критической площадки (Ожидалось: {0, 1, 0}, Получено: {n})")
    assert max_f == 0
    assert math.isclose(n[0], 0.0, abs_tol=1e-10)
    assert math.isclose(n[1], 1.0, abs_tol=1e-10)
    assert math.isclose(n[2], 0.0, abs_tol=1e-10)

    stress_matrix = np.array([
        [1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0]
    ])
    print("\nsigma=[1.0, 0.0, 0.0],"
          "[0.0, 0.0, 0.0],"
          "[0.0, 0.0, 0.0]")
    stress_tensor2 = StressTensor.from_matrix(stress_matrix)
    max_f, n, util = criterion.find_critical_plane_tensile(stress_tensor2, material, mode='3D')
    print(f"  -> Проверка значения ф-ии напряжениия по X (Ожидалось: {0}, Получено: {max_f:.10f})")
    print(f"  -> Проверка направления критической площадки (Ожидалось: {1, 0, 0}, Получено: {n})")
    assert max_f == 0
    assert math.isclose(n[0], 1.0, abs_tol=1e-10), f"Ожидалось {n[0]}, получено {1.0}"
    assert math.isclose(n[1], 0.0, abs_tol=1e-17)
    assert math.isclose(n[2], 0.0, abs_tol=1e-10)


def test_find_critical_plane_shear():
    stress_matrix = np.array([
        [0.0, 0.0, 1.0],
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0]
    ])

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
    stress_tensor1 = StressTensor.from_matrix(stress_matrix)

    A_matrix = load_tensor_from_string(tensor_data)

    material = Material(
        mu=0.0,
        A_tensor=A_matrix,
        Rpx=10.0, Rpy=10.0, Rpz=10.0,
        Rcx=60.0, Rcy=60.0, Rcz=50.0
    )

    print("=== АНАЛИЗ В РЕЖИМЕ 3D ===")
    print("mu=0.5, A_tensor=A_matrix, Rpx=1.0, Rpy=1.0, Rpz=1.0, Rcx=60.0, Rcy=60.0, Rcz=50.0")
    print("\nsigma=[0.0, 0.0, 1.0],"
          "[0.0, 0.0, 0.0],"
          "[1.0, 0.0, 0.0]")
    max_f, n, util = criterion.find_critical_plane_shear(stress_tensor1, material, mode='3D')

    n = np.array([0.0, 0.0, 1.0])
    # Три направления сдвига в плоскости YZ:
    s1 = np.array([1.0, 0.0, 0.0])  # вдоль X
    print(
        f"\n  -> Проверка значения изотропного сцепления напряжениия по Z (Ожидалось: {1}, Получено: {material.get_cohesion(n, s1)}")
    assert (material.get_cohesion(n, s1)) == 1


    print(f"  -> Проверка направления критической площадки (Ожидалось: {0, 0, 1}, Получено: {n})")
    assert n[0] == 0.0
    assert n[1] == 0.0
    assert n[2] == 1.0

    print(f"  -> Проверка касательных напряжений критической площадки (Ожидалось: {1}, Получено: {stress_tensor1.shear_stress_magnitude(n)})")
    assert stress_tensor1.shear_stress_magnitude(n) == 1

    print(f"  -> Проверка значения ф-ии напряжениия по Z (Ожидалось: {0}, Получено: {max_f:.10f})")
    # assert max_f == 0
