import numpy as np
import matplotlib.pyplot as plt


def mohr_coulomb_step_hardening(eps_tr, gam_tr, sig_old, tau_old, kappa_old, kn, ks, c0, phi, psi, H):
    """
    Шаг интегрирования напряжений с учетом параметра упрочнения H.
    ПРАВИЛО ЗНАКОВ: Растяжение (+), Сжатие (-).
    """
    # 1. Упругий прогноз
    sig_tr = sig_old + kn * eps_tr
    tau_tr = tau_old + ks * gam_tr

    # Отрыв (площадка не работает на растяжение)
    if sig_tr > 0:
        return 0.0, 0.0, kappa_old

    # Вычисляем текущее сцепление с учетом накопленной пластики (УПРОЧНЕНИЕ)
    c_current = c0 + H * kappa_old

    # 2. Проверка критерия текучести
    f_tr = abs(tau_tr) + sig_tr * np.tan(phi) - c_current

    if f_tr <= 0:
        # Упругое состояние
        return sig_tr, tau_tr, kappa_old
    else:
        # Пластическое состояние
        # Знаменатель теперь включает параметр упрочнения H
        denom = ks + kn * np.tan(phi) * np.tan(psi) + H
        d_lambda = f_tr / denom

        # Корректируем напряжения
        sig_new = sig_tr - kn * d_lambda * np.tan(psi)
        tau_new = tau_tr - ks * d_lambda * np.sign(tau_tr)

        # Обновляем параметр накопленной пластической деформации
        kappa_new = kappa_old + d_lambda

        if sig_new > 0:
            sig_new = 0.0
            tau_new = 0.0

        return sig_new, tau_new, kappa_new


# ==========================================
# 1. Задание параметров модели
# ==========================================
kn = 1000.0
ks = 800.0
c0 = 2.0  # НАЧАЛЬНОЕ сцепление, МПа
phi = np.radians(30.0)
psi = np.radians(0.0)  # Отключим дилатансию, чтобы выделить эффект упрочнения

# ==========================================
# 2. Формирование истории нагружения
# ==========================================
n_steps_compression = 100
n_steps_shear = 400
total_steps = n_steps_compression + n_steps_shear

eps_history = np.zeros(total_steps)
gam_history = np.zeros(total_steps)

# Сжатие
eps_history[:n_steps_compression] = np.linspace(0, -0.005, n_steps_compression)
# Сдвиг
eps_history[n_steps_compression:] = eps_history[n_steps_compression - 1]
gam_history[n_steps_compression:] = np.linspace(0, 0.02, n_steps_shear)


# ==========================================
# 3. Функция для полного расчета (чтобы прогнать для разных H)
# ==========================================
def run_simulation(H_val):
    sigma = np.zeros(total_steps)
    tau = np.zeros(total_steps)
    kappa = 0.0  # Начальная пластическая деформация

    for i in range(1, total_steps):
        d_eps = eps_history[i] - eps_history[i - 1]
        d_gam = gam_history[i] - gam_history[i - 1]

        s_new, t_new, k_new = mohr_coulomb_step_hardening(
            d_eps, d_gam,
            sigma[i - 1], tau[i - 1], kappa,
            kn, ks, c0, phi, psi, H_val
        )

        sigma[i] = s_new
        tau[i] = t_new
        kappa = k_new  # Запоминаем накопленную пластику для следующего шага

    return sigma, tau


# Запускаем два варианта: Идеально-пластический и с Упрочнением
sigma_ideal, tau_ideal = run_simulation(H_val=0.0)  # Идеальная пластичность
sigma_hard, tau_hard = run_simulation(H_val=150.0)  # Линейное упрочнение
sigma_soft, tau_soft = run_simulation(H_val=-100.0)  # Разупрочнение (Softening)

# ==========================================
# 4. Построение графиков
# ==========================================
plt.figure(figsize=(10, 6))

plt.plot(gam_history, tau_ideal, 'b-', linewidth=2, label=r'Идеальная пластичность ($H = 0$)')
plt.plot(gam_history, tau_hard, 'r--', linewidth=2, label=r'Упрочнение ($H = 150$)')
plt.plot(gam_history, tau_soft, 'g-.', linewidth=2, label=r'Разупрочнение ($H = -100$)')

plt.axvline(gam_history[n_steps_compression], color='gray', linestyle=':', label='Начало сдвига')

plt.title('Влияние параметра упрочнения $H$ на график сдвига')
plt.xlabel(r'Деформация сдвига, $\gamma$')
plt.ylabel(r'Касательное напряжение $\tau$, МПа')
plt.grid(True)
plt.legend()

plt.tight_layout()
plt.show()
