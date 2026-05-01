import numpy as np
import criterion
from tensor import StressTensor
from material import Material, load_tensor_from_string


def main():
    stress_matrix = np.array([
        [0.0, 0.0, 1.0],
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0]
    ])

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

    stress_tensor = StressTensor.from_matrix(stress_matrix)

    A_matrix = load_tensor_from_string(tensor_data)

    material = Material(
        mu=-0.0,
        A_tensor=A_matrix,
        Rpx=10.0, Rpy=10.0, Rpz=10.0,
        Rcx=60.0, Rcy=60.0, Rcz=50.0
    )

    print("=== АНАЛИЗ В РЕЖИМЕ 3D ===")

    print(f"  Начальное сцепление на площадке: {material.get_cohesion([0, 0, 1], [0, 1, 0])}")

    try:
        max_f_shear, n_shear, util_shear = criterion.find_critical_plane_shear(stress_tensor, material, mode='2D_XZ')
        print("[Сдвиг]")
        print(f"  Макс. значение функции: {max_f_shear:.4f}")
        print(f"  Вектор нормали:         {n_shear}")
        print(f"  Начальное сцепление на площадке: {material.get_cohesion(n_shear,[0,0,1])}")
        print(f"  Касательное напряжение на площадке: {stress_tensor.shear_stress_magnitude(n_shear)}")
        print(f"  Коэфф. использования:   {util_shear:.4f}\n")
    except Exception as e:
        print(f"[Сдвиг] Ошибка выполнения: {e}\n")

    try:
        max_f_tensile, n_tensile, util_tensile = criterion.find_critical_plane_tensile(stress_tensor, material,
                                                                                       mode='3D')
        print("[Растяжение]")
        print(f"  Макс. значение функции: {max_f_tensile:.4f}")
        print(f"  Вектор нормали:         {n_tensile}")
        print(f"  Коэфф. использования:   {util_tensile:.4f}\n")
    except Exception as e:
        print(f"[Растяжение] Ошибка выполнения: {e}\n")

    try:
        max_f_comp, n_comp, util_comp = criterion.find_critical_plane_compression(stress_tensor, material, mode='3D')
        print("[Сжатие]")
        print(f"  Макс. значение функции: {max_f_comp:.4f}")
        print(f"  Вектор нормали:         {n_comp}")
        print(f"  Коэфф. использования:   {util_comp:.4f}\n")
    except Exception as e:
        print(f"[Сжатие] Ошибка выполнения: {e}\n")

    print("=== АНАЛИЗ В РЕЖИМЕ 2D_XZ ===")

    try:
        max_f_tensile_2d, n_tensile_2d, util_tensile_2d = criterion.find_critical_plane_tensile(stress_tensor, material,
                                                                                                mode='2D_XZ')
        print("[Растяжение 2D_XZ]")
        print(f"  Макс. значение функции: {max_f_tensile_2d:.4f}")
        print(f"  Вектор нормали:         {n_tensile_2d}")
        print(f"  Коэфф. использования:   {util_tensile_2d:.4f}\n")
    except Exception as e:
        print(f"[Растяжение 2D_XZ] Ошибка выполнения: {e}\n")


if __name__ == '__main__':
    main()