import numpy as np
from scipy.optimize import minimize
import pandas as pd

# Предполагается, что material, tensor, criterion импортированы
from material import *
from tensor import *
from criterion import *


def parse_tensors_from_excel(file_path="Опыты.xlsx", sheet_name="Пейдж_сдвиг"):
    df = pd.read_excel(file_path, sheet_name=sheet_name, usecols="A:C", header=None)
    df.columns = ['sigma_1', 'sigma_2', 'alpha_deg']

    df['sigma_1'] = pd.to_numeric(df['sigma_1'], errors='coerce')
    df['sigma_2'] = pd.to_numeric(df['sigma_2'], errors='coerce')
    df['alpha_deg'] = pd.to_numeric(df['alpha_deg'], errors='coerce')
    df = df.dropna()

    tensors = []
    for _, row in df.iterrows():
        sigma_1 = row['sigma_1']
        sigma_2 = row['sigma_2']
        alpha_rad = np.radians(row['alpha_deg'])

        tensor = StressTensor.from_principal_2d(sigma_1, sigma_2, alpha_rad)
        tensors.append(tensor)

    return tensors


def create_A_tensor_from_params(params):
    """
    Создает матрицу 9x9 из массива параметров (диагональная).
    """
    return np.diag(params)


def loss_function_discrete(A_params, material, stress_tensors, angles_rad, mode='2D_XZ'):
    """
    Оптимизированная функция потерь.
    Проверяет критерий только для заданного списка углов.
    """
    material.A_tensor = create_A_tensor_from_params(A_params)
    total_error = 0.0

    for stress_tensor in stress_tensors:
        max_f = -np.inf
        for angle in angles_rad:
            params = [angle]
            f_val, _, _, _ = calculate_criterion_shear(params, stress_tensor, material, mode)
            if f_val > max_f:
                max_f = f_val
        total_error += max_f ** 2

    return total_error


# --- ПРОЦЕСС ОПТИМИЗАЦИИ ---

dataset_stress_tensors = parse_tensors_from_excel()
mat = Material(mu=-0.7) # Убедитесь, что отрицательное трение - это то, что вам нужно по физике

discrete_angles_deg = np.arange(20, 70, 5)
discrete_angles_rad = np.radians(discrete_angles_deg)

# 1. ИСПРАВЛЕНИЕ: Даем начальное приближение внутри границ (например, 10)
initial_guess = np.ones(9)*0.4

# 2. ИСПРАВЛЕНИЕ: Расширяем границы. От 0.0001 до 500.0 (чтобы был запас для МПа)
bounds = [(0.2, 0.9) for _ in range(9)]

print(f"Начинаем подбор тензора A (проверка по {len(discrete_angles_deg)} углам: {discrete_angles_deg})...")

# 3. ИСПРАВЛЕНИЕ: Меняем метод на 'Powell'. Он работает БЕЗ вычисления производных
# и отлично справляется с функциями, где есть условия if или max()
result = minimize(
    loss_function_discrete,
    x0=initial_guess,
    args=(mat, dataset_stress_tensors, discrete_angles_rad, '2D_XZ'),
    method='COBYLA',
    bounds=bounds,
    options={'disp': True, 'maxiter': 1000}
)

if result.success or result.status == 0: # Метод Powell иногда останавливается по ftol, считая это успехом
    print("Оптимизация успешно завершена!")
    best_A_params = result.x
    best_A_tensor = create_A_tensor_from_params(best_A_params)
    mat.A_tensor = best_A_tensor

    # --- СОХРАНЕНИЕ РЕЗУЛЬТАТОВ В ФАЙЛ ---
    output_filename = "tensor_A_output.txt"
    header_text = "Tensor A reshaped to 9x9 matrix. Indices: ij vs kl"

    np.savetxt(
        output_filename,
        best_A_tensor,
        fmt="%.6f",
        delimiter=" ",
        header=header_text,
        comments="# "
    )
    print(f"Тензор успешно сохранен в файл: {output_filename}")

else:
    print("Оптимизация не сошлась:", result.message)
    # Даже если не сошлась до идеала, все равно выведем то, что получилось
    print("Лучшее найденное значение A:")
    print(result.x)
