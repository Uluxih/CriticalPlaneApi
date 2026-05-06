import numpy as np
import matplotlib.pyplot as plt


def mohr_coulomb_step_nonlinear(eps_tr, gam_tr, sig_old, tau_old, kappa_old,
                                kn, ks, c0, phi, psi,
                                hardening_func):
    """
    Шаг интегрирования с нелинейной эволюцией параметров прочности.

    Параметры:
    hardening_func : callable, принимает kappa (текущая пластическая деформация)
                     и возвращает текущее сцепление c_current (и, опционально, phi_current)
    """
    # 1. Упругий прогноз
    sig_tr = sig_old + kn * eps_tr
    tau_tr = tau_old + ks * gam_tr

    if sig_tr > 0:  # отрыв
        return 0.0, 0.0, kappa_old

    # 2. Получить текущие параметры прочности (нелинейная зависимость)
    c_current = hardening_func(kappa_old)  # здесь может быть и phi_current, если нужно

    # 3. Критерий текучести Мора–Кулона
    f_tr = abs(tau_tr) + sig_tr * np.tan(phi) - c_current

    if f_tr <= 0:
        return sig_tr, tau_tr, kappa_old
    else:
        # Пластическая коррекция (ассоциированный или неассоциированный закон)
        # Для простоты оставляем tan(psi) – дилатансию, H заменяем на d(c)/d(kappa)
        # Производная сцепления по kappa для вычисления знаменателя
        # При численном шаге можно использовать конечную разность:
        delta_kappa = 1e-8
        c_next = hardening_func(kappa_old + delta_kappa)
        dcdkappa = (c_next - c_current) / delta_kappa  # модуль упрочнения

        denom = ks + kn * np.tan(phi) * np.tan(psi) + dcdkappa
        d_lambda = f_tr / denom

        sig_new = sig_tr - kn * d_lambda * np.tan(psi)
        tau_new = tau_tr - ks * d_lambda * np.sign(tau_tr)
        kappa_new = kappa_old + d_lambda

        if sig_new > 0:
            sig_new = 0.0
            tau_new = 0.0

        return sig_new, tau_new, kappa_new


# ------------------------------------------------------------
# 1. Задание параметров модели
# ------------------------------------------------------------
kn = 1000.0
ks = 800.0
c0 = 2.0  # начальное сцепление, МПа
phi = np.radians(00.0)
psi = np.radians(0.0)  # дилатансия отключена

# ------------------------------------------------------------
# 2. История нагружения (сжатие + сдвиг)
# ------------------------------------------------------------
n_steps_compression = 100
n_steps_shear = 400
total_steps = n_steps_compression + n_steps_shear

eps_history = np.zeros(total_steps)
gam_history = np.zeros(total_steps)

eps_history[:n_steps_compression] = np.linspace(0, -0.005, n_steps_compression)
eps_history[n_steps_compression:] = eps_history[n_steps_compression - 1]
gam_history[n_steps_compression:] = np.linspace(0, 0.02, n_steps_shear)


# ------------------------------------------------------------
# 3. Функция для прогона с произвольной функцией упрочнения
# ------------------------------------------------------------
def run_simulation(hardening_func):
    sigma = np.zeros(total_steps)
    tau = np.zeros(total_steps)
    kappa = 0.0

    for i in range(1, total_steps):
        d_eps = eps_history[i] - eps_history[i - 1]
        d_gam = gam_history[i] - gam_history[i - 1]

        s_new, t_new, k_new = mohr_coulomb_step_nonlinear(
            d_eps, d_gam,
            sigma[i - 1], tau[i - 1], kappa,
            kn, ks, c0, phi, psi,
            hardening_func
        )
        sigma[i] = s_new
        tau[i] = t_new
        kappa = k_new
    return sigma, tau


# ------------------------------------------------------------
# 4. Определение различных нелинейных законов
# ------------------------------------------------------------
# 4a. Идеальная пластичность (постоянное сцепление)
def ideal_hardening(kappa):
    return c0


# 4b. Экспоненциальное упрочнение: c(kappa) = c0 + (cmax - c0)*(1 - exp(-alpha * kappa))
cmax = 3.0  # предельное сцепление, МПа
alpha = 100.0  # скорость насыщения


def hardening_hard(kappa):
    return c0 + (cmax - c0) * (1 - np.exp(-alpha * kappa))


# 4c. Экспоненциальное разупрочнение: c(kappa) = c0 - (c0 - cres)*(1 - exp(-beta * kappa))
cres = 0.5  # остаточное сцепление, МПа
beta = 200.0


def hardening_soft(kappa):
    return c0 - (c0 - cres) * (1 - np.exp(-beta * kappa))


# Запуск расчётов
sigma_ideal, tau_ideal = run_simulation(ideal_hardening)
sigma_hard, tau_hard = run_simulation(hardening_hard)
sigma_soft, tau_soft = run_simulation(hardening_soft)

# ------------------------------------------------------------
# 5. Построение графиков
# ------------------------------------------------------------
plt.figure(figsize=(10, 6))

plt.plot(gam_history, tau_ideal, 'b-', linewidth=2, label='Идеальная пластичность')
plt.plot(gam_history, tau_hard, 'r--', linewidth=2, label='Экспоненциальное упрочнение')
plt.plot(gam_history, tau_soft, 'g-.', linewidth=2, label='Экспоненциальное разупрочнение')

plt.axvline(gam_history[n_steps_compression], color='gray', linestyle=':', label='Начало сдвига')
plt.title('Нелинейная эволюция сцепления (экспоненциальный закон)')
plt.xlabel(r'Деформация сдвига $\gamma$')
plt.ylabel(r'Касательное напряжение $\tau$, МПа')
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()

# Дополнительно: график эволюции сцепления в зависимости от накопленной пластики
kappa_vals = np.linspace(0, 0.04, 200)
c_ideal = [ideal_hardening(k) for k in kappa_vals]
c_hard = [hardening_hard(k) for k in kappa_vals]
c_soft = [hardening_soft(k) for k in kappa_vals]

plt.figure(figsize=(8, 4))
plt.plot(kappa_vals, c_ideal, 'b-', label='Идеальная')
plt.plot(kappa_vals, c_hard, 'r--', label='Упрочнение')
plt.plot(kappa_vals, c_soft, 'g-.', label='Разупрочнение')
plt.xlabel(r'Накопленная пластическая деформация $\kappa$')
plt.ylabel(r'Сцепление $c$, МПа')
plt.title('Нелинейные законы эволюции сцепления')
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()