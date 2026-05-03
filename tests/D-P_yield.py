import numpy as np


def get_elastic_matrix(E, nu):
    """Создает матрицу упругости 6x6 для изотропного материала."""
    K = E / (3.0 * (1.0 - 2.0 * nu))  # Модуль объемного сжатия
    G = E / (2.0 * (1.0 + nu))  # Модуль сдвига

    D = np.zeros((6, 6))
    c1 = K + 4.0 / 3.0 * G
    c2 = K - 2.0 / 3.0 * G

    D[0:3, 0:3] = c2
    np.fill_diagonal(D[0:3, 0:3], c1)
    np.fill_diagonal(D[3:6, 3:6], G)
    return D, K, G


def get_invariants(stress):
    """Вычисляет инварианты I1, J2 и девиатор напряжений s."""
    I1 = stress[0] + stress[1] + stress[2]
    p = I1 / 3.0

    # Девиатор напряжений
    s = stress.copy()
    s[0:3] -= p

    # Второй инвариант девиатора J2
    J2 = 0.5 * (s[0] ** 2 + s[1] ** 2 + s[2] ** 2) + s[3] ** 2 + s[4] ** 2 + s[5] ** 2

    return I1, J2, s


def drucker_prager_step(stress_n, d_strain, props):
    """
    Шаг интегрирования модели Друкера-Прагера.

    Параметры:
    stress_n : array(6) - Вектор напряжений с прошлого шага
    d_strain : array(6) - Приращение полных деформаций на текущем шаге
    props    : dict     - Свойства материала {E, nu, alpha, k, beta}

    Возвращает:
    stress_new : array(6) - Обновленный вектор напряжений
    plastic_d_strain : array(6) - Приращение пластических деформаций
    """

    E = props['E']
    nu = props['nu']
    alpha = props['alpha']
    k = props['k']
    beta = props['beta']  # Если beta = alpha, закон ассоциированный

    D, K, G = get_elastic_matrix(E, nu)

    # ==========================================
    # ШАГ 1: Упругий предсказатель (Elastic Predictor)
    # ==========================================
    stress_trial = stress_n + D @ d_strain
    I1_tr, J2_tr, s_tr = get_invariants(stress_trial)
    sqrt_J2_tr = np.sqrt(J2_tr) if J2_tr > 0 else 0.0

    # ==========================================
    # ШАГ 2: Проверка условия текучести (Yield Check)
    # ==========================================
    F_trial = alpha * I1_tr + sqrt_J2_tr - k

    TOL = 1e-8 * k  # Допуск на погрешность

    if F_trial <= TOL:
        # Процесс упругий
        return stress_trial, np.zeros(6)

    # ==========================================
    # ШАГ 3: Пластический корректор (Return Mapping)
    # ==========================================

    # Вычисляем множитель пластичности d_lambda для возврата на гладкий конус
    # Знаменатель: dF/dSigma * D * dG/dSigma
    denominator = 9.0 * K * alpha * beta + G
    d_lambda = F_trial / denominator

    # Проверяем, не вышли ли мы за вершину конуса (Apex check)
    if sqrt_J2_tr - d_lambda * G < 0:
        # --- ВЕТВЬ Б: Возврат в вершину конуса (Apex Return) ---
        # Напряжения становятся чисто гидростатическими
        I1_new = k / alpha
        stress_new = np.zeros(6)
        stress_new[0:3] = I1_new / 3.0

        # Приращение пластических деформаций (упрощенно через разность)
        d_strain_e = np.linalg.solve(D, stress_new - stress_n)
        plastic_d_strain = d_strain - d_strain_e

    else:
        # --- ВЕТВЬ А: Возврат на гладкую поверхность конуса ---
        I1_new = I1_tr - 9.0 * K * beta * d_lambda

        # Обновление девиатора (радиальный возврат)
        factor = 1.0 - (d_lambda * G) / sqrt_J2_tr
        s_new = s_tr * factor

        # Сборка нового тензора напряжений
        stress_new = s_new.copy()
        stress_new[0:3] += I1_new / 3.0

        # Градиент пластического потенциала dG/dSigma
        dG_dsigma = np.zeros(6)
        dG_dsigma[0:3] = beta
        if sqrt_J2_tr > 0:
            # Для касательных напряжений в Фойгте множитель не нужен,
            # но s_tr содержит инженерные сдвиги, поэтому делим s на 2*sqrt(J2)
            dG_dsigma += s_tr / (2.0 * sqrt_J2_tr)

        plastic_d_strain = d_lambda * dG_dsigma

    return stress_new, plastic_d_strain


if __name__ == "__main__":
    # Свойства материала (например, грунт)
    props = {
        'E': 20e6,  # Модуль Юнга (Па)
        'nu': 0.3,  # Коэффициент Пуассона
        'alpha': 0.1,  # Параметр трения Друкера-Прагера
        'k': 50000,  # Параметр сцепления (Па)
        'beta': 0.0  # Угол дилатансии = 0 (неассоциированный закон, объем не меняется при сдвиге)
    }

    # Начальные напряжения (нулевые)
    stress_old = np.zeros(6)

    # Приращение деформации (чистый сдвиг, достаточно большой, чтобы вызвать пластику)
    # Вектор: [eps_x, eps_y, eps_z, gamma_xy, gamma_yz, gamma_zx]
    d_strain = np.array([0.0, 0.0, 0.0, 0.01, 0.0, 0.0])

    # Расчет шага
    stress_new, p_strain = drucker_prager_step(stress_old, d_strain, props)

    # Проверка результата
    print("Новые напряжения (Па):")
    print(np.round(stress_new, 2))

    print("\nПриращение пластической деформации:")
    print(np.round(p_strain, 6))

    # Проверка функции текучести (должна быть ~0)
    I1, J2, s = get_invariants(stress_new)
    F = props['alpha'] * I1 + np.sqrt(J2) - props['k']
    print(f"\nЗначение функции текучести F: {F:.2e} (Должно быть близко к 0)")
