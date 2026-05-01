import numpy as np
from scipy.optimize import minimize
import sys


def calculate_strength_a(A_tensor, n_vec, s_vec):
    """Вычисляет прочность a = sqrt( A_ijkl * n_i * s_j * n_k * s_l )"""
    # Свертка по правилу Эйнштейна
    sum_val = np.einsum('ijkl,i,j,k,l->', A_tensor, n_vec, s_vec, n_vec, s_vec)

    # Защита от отрицательного корня
    if sum_val < -1e-9:
        return np.nan
    elif sum_val < 0:
        sum_val = 0.0

    return np.sqrt(sum_val)

def normalize(vec):
    """Делает вектор единичным."""
    vec = np.array(vec, dtype=float)
    norm = np.linalg.norm(vec)
    if norm < 1e-12: return vec
    return vec / norm



def objective_function(flat_A_params, training_data):
    """Функция ошибки (Loss function)."""
    A_tensor_current = flat_A_params.reshape((3, 3, 3, 3))
    total_squared_error = 0.0
    penalty = 0.0

    for n_vec, s_vec, target_a in training_data:
        predicted_a = calculate_strength_a(A_tensor_current, n_vec, s_vec)

        if np.isnan(predicted_a):
            penalty += 1e5  # Штраф
            continue

        error = predicted_a - target_a
        total_squared_error += error ** 2

    # Возвращаем среднеквадратичную ошибку
    return (total_squared_error / len(training_data)) + penalty

def fit_tensor_A(training_data, initial_guess_val=10.0):
    """Подбирает 81 компонент тензора A."""
    print(f"Начинаем подбор параметров на {len(training_data)} точках данных...")

    # Инициализация: диагональная матрица для старта
    A_init = np.zeros((3, 3, 3, 3))
    for i in range(3):
        A_init[i, i, i, i] = initial_guess_val ** 2
        # Добавляем немного сдвиговой жесткости для стабильности
        for j in range(3):
            if i != j:
                A_init[i, j, i, j] = initial_guess_val ** 2

    flat_A_init = A_init.flatten()

    # Запуск оптимизации
    result = minimize(
        fun=objective_function,
        x0=flat_A_init,
        args=(training_data,),
        method='L-BFGS-B',
        options={'disp': True, 'maxiter': 20000, 'ftol': 1e-12, 'gtol': 1e-12}
    )

    if result.success:
        print(f"\nОптимизация успешно завершена! MSE: {result.fun:.6f}")
        return result.x.reshape((3, 3, 3, 3))
    else:
        print(f"\nОптимизация остановлена. Причина: {result.message}")
        return result.x.reshape((3, 3, 3, 3))


# ==========================================
# 2. ГЕНЕРАЦИЯ ДАННЫХ И СИММЕТРИЗАЦИЯ
# ==========================================

def generate_21_data_points(targets_dict):
    data = []
    X = np.array([1, 0, 0], dtype=float);
    Y = np.array([0, 1, 0], dtype=float);
    Z = np.array([0, 0, 1], dtype=float)

    # Группа 1: Нормаль к Y
    n1 = Y;
    data.append((n1, X, targets_dict['1a']));
    data.append((n1, Z, targets_dict['1b']));
    data.append((n1, normalize(X + Z), targets_dict['1c']))
    # Группа 2: Нормаль к Z
    n2 = Z;
    data.append((n2, X, targets_dict['2a']));
    data.append((n2, Y, targets_dict['2b']));
    data.append((n2, normalize(X + Y), targets_dict['2c']))
    # Группа 3: Нормаль к X
    n3 = X;
    data.append((n3, Y, targets_dict['3a']));
    data.append((n3, Z, targets_dict['3b']));
    data.append((n3, normalize(Y + Z), targets_dict['3c']))
    return data


def symmetrize_data_orthotropic(original_data):
    """
    Создает зеркальные копии точек для обеспечения строгой симметрии
    относительно плоскостей XY, YZ, XZ.
    """
    symmetrized_data = []
    print("Применение симметрии (отражение по осям)...")

    # Для каждой исходной точки создаем 8 вариантов (комбинации знаков +/-)
    for n_base, s_base, target in original_data:
        for sx in [1, -1]:
            for sy in [1, -1]:
                for sz in [1, -1]:
                    # Отражаем компоненты векторов
                    mult = np.array([sx, sy, sz])
                    n_sym = n_base * mult
                    s_sym = s_base * mult

                    symmetrized_data.append((n_sym, s_sym, target))

    print(f"Исходных точек: {len(original_data)}. Точек после симметризации: {len(symmetrized_data)}.")
    return symmetrized_data



# ==========================================
# 4. ЗАПУСК
# ==========================================
if __name__ == "__main__":
    # --- 1. ЗАДАНИЕ ЦЕЛЕЙ ---
    target_values = {
        '1a': 0.45, '1b': 0.45, '1c': 0.45,  # Нормаль Y
        '2a': 0.725, '2b': 0.725, '2c': 0.725,  # Нормаль Z (СЛАБАЯ)
        '3a': 0.45, '3b': 0.45, '3c': 0.45,  # Нормаль X
        # '4a': 1.0, '4b': 1.0, '4c': 1.0,  # Нормаль XZ
        # '5a': 1.0, '5b': 1.0, '5c': 1.0,  # Нормаль YZ
        # '6a': 1.0, '6b': 1.0, '6c': 1.0,  # Нормаль XY
        # '7a': 1.0, '7b': 1.0, '7c': 1.0  # Нормаль сложная
    }

    avg_target = np.mean(list(target_values.values()))

    # --- 2. ГЕНЕРАЦИЯ И СИММЕТРИЗАЦИЯ ---
    raw_data = generate_21_data_points(target_values)
    # ВОТ ЗДЕСЬ ИСПРАВЛЕНИЕ АСИММЕТРИИ:
    full_training_data = symmetrize_data_orthotropic(raw_data)

    # --- 3. ПОДБОР ТЕНЗОРА ---
    optimized_A = fit_tensor_A(full_training_data, initial_guess_val=avg_target)

    if optimized_A is None:
        print("Не удалось подобрать тензор. Выход.")
        sys.exit()

    # --- 4. ПРОВЕРКА ТОЧЕК ---
    # Для проверки берем исходные 21 точку + ваши дополнительные
    check_points = []
    keys = list(target_values.keys())
    for i, (n, s, t) in enumerate(raw_data):
        check_points.append({'n': n, 's': s, 'desc': f'Обучающая [{keys[i]}]. Цель: {t:.2f}'})

    # Дополнительные проверки
    check_points.append({'n': [0, 0.707, 0.707], 's': [0, 0.707, -0.707], 'desc': 'Доп: Диагональ YZ'})
    check_points.append({'n': [1, 1, 1], 's': [1, -1, 0], 'desc': 'Доп: Диагональ куба'})

    print("\n" + "=" * 80)
    print(f"РЕЗУЛЬТАТЫ ПРОВЕРКИ")
    print("=" * 80)

    for i, item in enumerate(check_points):
        n_norm = normalize(item['n'])
        s_norm = normalize(item['s'])
        res = calculate_strength_a(optimized_A, n_norm, s_norm)
        print(f"{i + 1:<3} | {item['desc']:<45} | {res:.6f}")

    # --- 5. ВЫВОД ПАРАМЕТРОВ ---
    print("\n" + "=" * 80)
    print("ТЕНЗОР A (81 компонент)")
    print("=" * 80)
    np.set_printoptions(precision=4, suppress=True, linewidth=120)
    print(optimized_A)

    # 5.1 СОХРАНЕНИЕ В ФАЙЛ (НОВОЕ)
    # ==========================================

    # Способ 2: Сохранение в текстовый файл .txt (читаемый)
    # Мы преобразуем 4D тензор (3x3x3x3) в 2D матрицу (9x9) для записи
    txt_filename = 'optimized_tensor.txt'
    flat_matrix = optimized_A.reshape(9, 9)
    header_text = "Tensor A reshaped to 9x9 matrix. Indices: ij vs kl"
    np.savetxt(txt_filename, flat_matrix, fmt='%.6f', header=header_text)
    print(f"[INFO] Тензор сохранен в текстовом формате: {txt_filename}")