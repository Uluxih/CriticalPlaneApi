import numpy as np


def compute_tangent_matrix_loc(sig_n, tau, kappa, kn, ks, c0, phi, psi, hardening_func):
    """
    Возвращает касательную матрицу D_ep_loc (2x2) в локальной системе (n, t).
    Если sig_n >= 0 (раскрытие), возвращает нулевую матрицу.
    hardenging_func: функция c(kappa) и её производная? Нам нужна H = dc/dkappa.
    Для простоты H вычисляется численно.
    """
    if sig_n >= 0:  # трещина раскрыта - напряжений нет и жесткость нулевая
        return np.zeros((2, 2))

    # Вычисляем H = d(c)/d(kappa) в текущей точке
    delta = 1e-8
    c_curr = hardening_func(kappa)
    c_next = hardening_func(kappa + delta)
    H = (c_next - c_curr) / delta

    tan_phi = np.tan(phi)
    tan_psi = np.tan(psi)
    sgn_tau = np.sign(tau) if tau != 0 else 1.0  # предположим, что направление определено

    denom = kn * tan_phi * tan_psi + ks + H
    if denom == 0:
        return np.zeros((2, 2))  # вырожденный случай

    # Матрица D_e
    De = np.array([[kn, 0], [0, ks]])

    a = np.array([tan_psi, sgn_tau])  # направление течения
    b = np.array([tan_phi, sgn_tau])  # нормаль к поверхности текучести

    De_a = De @ a
    bT_De = b @ De

    Dep = De - np.outer(De_a, bT_De) / denom
    return Dep


def transform_to_global(Dep_loc, angle_rad):
    """
    Dep_loc: 2x2 матрица (sigma_n, tau) или можно передать 3x3 расширенную.
    Здесь для 2D плоской задачи: build D_loc_full (3x3) и преобразовать.
    """
    c = np.cos(angle_rad)
    s = np.sin(angle_rad)

    # Расширяем Dep_loc до 3x3: (n, t, nt)
    D_full = np.zeros((3, 3))
    D_full[0:2, 0:2] = Dep_loc
    # Добавляем упругую жесткость для направления t (вдоль трещины) - например, модуль Юнга E
    # Но E нам не задан. Для простоты предположим, что материал в направлении t упруг с модулем E0.
    # Однако ваш закон не описывает это. Можно взять E0 = kn (или что-то подобное).
    # Я для примера возьму E0 = 1000 (как kn), но это упрощение.
    # В реальном fixed crack model обычно используется модуль неповрежденного материала.
    E0 = 1000.0  # фиктивный модуль для направления вдоль трещины, можно задать параметром
    D_full[1, 1] = E0  # σ_t - ε_t
    # Компонента γ_nt уже учтена в Dep_loc[1,1]? В Dep_loc[1,1] отвечает за dτ/dγ, это ks или что-то.
    # В D_full[2,2] должен быть сдвиговой модуль G, но у нас Dep_loc уже включает пластический сдвиг.
    # В расширенной матрице 3x3 позиция (2,2) соответствует γ_nt, и она уже задана Dep_loc[1,1] в D_full,
    # но индексация: 0->n, 1->t, 2->nt. Тогда Dep_loc[0,0] -> D_full[0,0]; Dep_loc[0,1] -> D_full[0,2];
    # Dep_loc[1,0] -> D_full[2,0]; Dep_loc[1,1] -> D_full[2,2]. То есть D_full[2,2] = Dep_loc[1,1];
    # D_full[1,1] = E0 для σ_t. Остальные связи: σ_t не зависит от ε_n и γ_nt, поэтому D_full[1,0]=D_full[1,2]=0;
    # σ_n не зависит от ε_t, D_full[0,1]=0; τ не зависит от ε_t, D_full[2,1]=0.
    D_full[0, 1] = D_full[1, 0] = 0
    D_full[1, 2] = D_full[2, 1] = 0
    # Переопределим D_full[0,2] и D_full[2,0] из Dep_loc[0,1] и Dep_loc[1,0]
    D_full[0, 2] = Dep_loc[0, 1]
    D_full[2, 0] = Dep_loc[1, 0]
    D_full[2, 2] = Dep_loc[1, 1]

    # Матрица преобразования деформаций (T)
    T = np.array([
        [c * c, s * s, c * s],
        [s * s, c * c, -c * s],
        [-2 * c * s, 2 * c * s, c * c - s * s]
    ])
    # Глобальная матрица жесткости: D_glob = T^T * D_full * T
    D_glob = T.T @ D_full @ T
    return D_glob


# Пример использования
if __name__ == "__main__":
    # Определим функцию сцепления (например, упрочнение)
    c0 = 2.0
    cmax = 6.0
    alpha = 250.0


    def hardening(kappa):
        return c0 + (cmax - c0) * (1 - np.exp(-alpha * kappa))


    # Состояние: sig_n = -1.0 (сжатие), tau = 1.5, kappa = 0.01
    Dep_loc = compute_tangent_matrix_loc(sig_n=-1.0, tau=1.5, kappa=0.01,
                                         kn=1000.0, ks=800.0, c0=c0, phi=np.radians(30),
                                         psi=np.radians(0), hardening_func=hardening)
    print("D_ep_loc (2x2):\n", Dep_loc)

    angle = np.radians(45)  # ориентация трещины 45 градусов
    D_glob = transform_to_global(Dep_loc, angle)
    print("D_glob (3x3):\n", D_glob)