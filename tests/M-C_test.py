import numpy as np
import matplotlib.pyplot as plt


def mohr_coulomb_step(eps_tr, gam_tr, sig_old, tau_old, kn, ks, c, phi, psi):
    """
    Вычисляет напряжения на одном шаге.
    ПРАВИЛО ЗНАКОВ: Растяжение (+), Сжатие (-).
    """
    # 1. Упругий прогноз (Trial state)
    sig_tr = sig_old + kn * eps_tr
    tau_tr = tau_old + ks * gam_tr

    # Отрыв (Tension cut-off): если площадка растянута, она не несет нагрузку
    if sig_tr > 0:
        return 0.0, 0.0

    # 2. Проверка критерия текучести Мора-Кулона
    # Так как сжатие отрицательно (sig_tr < 0), слагаемое + sig_tr * tan(phi)
    # будет уменьшать значение f, что физически означает рост прочности при сжатии.
    f_tr = abs(tau_tr) + sig_tr * np.tan(phi) - c

    if f_tr <= 0:
        # Упругое состояние: прогноз верен
        return sig_tr, tau_tr
    else:
        # Пластическое состояние: возврат на поверхность текучести
        denom = ks + kn * np.tan(phi) * np.tan(psi)
        d_lambda = f_tr / denom

        # Корректируем напряжения
        # При дилатансии площадка расширяется (положительная пласт. деформация),
        # поэтому упругая деформация уменьшается, и напряжение становится более сжимающим (-)
        sig_new = sig_tr - kn * d_lambda * np.tan(psi)
        tau_new = tau_tr - ks * d_lambda * np.sign(tau_tr)

        # Повторная проверка на отрыв после коррекции
        if sig_new > 0:
            sig_new = 0.0
            tau_new = 0.0

        return sig_new, tau_new


# ==========================================
# 1. Задание параметров модели
# ==========================================
kn = 1000.0  # Нормальная жесткость, МПа
ks = 800.0  # Сдвиговая жесткость, МПа
c = 2.0  # Сцепление (когезия), МПа
phi_deg = 30.0  # Угол внутреннего трения, градусы
psi_deg = 10.0  # Угол дилатансии, градусы (расширение при сдвиге)
psi_deg = 5

phi = np.radians(phi_deg)
psi = np.radians(psi_deg)

# ==========================================
# 2. Формирование истории нагружения (деформаций)
# ==========================================
n_steps_compression = 100
n_steps_shear = 400
total_steps = n_steps_compression + n_steps_shear

eps_history = np.zeros(total_steps)
gam_history = np.zeros(total_steps)

# Этап 1: Нормальное СЖАТИЕ (деформация идет в минус: от 0 до -0.005)
eps_history[:n_steps_compression] = np.linspace(0, -0.005, n_steps_compression)
gam_history[:n_steps_compression] = 0.0

# Этап 2: Фиксируем нормальную деформацию, задаем сдвиг (от 0 до 0.02)
eps_history[n_steps_compression:] = eps_history[n_steps_compression - 1]
gam_history[n_steps_compression:] = np.linspace(0, 0.02, n_steps_shear)

# Массивы для сохранения результатов
sigma = np.zeros(total_steps)
tau = np.zeros(total_steps)

# ==========================================
# 3. Расчетный цикл по алгоритму
# ==========================================
for i in range(1, total_steps):
    d_eps = eps_history[i] - eps_history[i - 1]
    d_gam = gam_history[i] - gam_history[i - 1]

    s_new, t_new = mohr_coulomb_step(
        d_eps, d_gam,
        sigma[i - 1], tau[i - 1],
        kn, ks, c, phi, psi
    )

    sigma[i] = s_new
    tau[i] = t_new

# ==========================================
# 4. Построение графиков
# ==========================================
# ВАЖНО: Перед строками с LaTeX (где есть \) теперь стоит префикс 'r'
plt.figure(figsize=(12, 5))

# График 1: Касательное напряжение от деформации сдвига
plt.subplot(1, 2, 1)
plt.plot(gam_history, tau, 'b-', linewidth=2, label=r'$\tau(\gamma)$')
plt.axvline(gam_history[n_steps_compression], color='gray', linestyle='--', label='Начало сдвига')
plt.title('График сдвига')
plt.xlabel(r'Деформация сдвига, $\gamma$')
plt.ylabel(r'Касательное напряжение $\tau$, МПа')
plt.grid(True)
plt.legend()

# График 2: Нормальное напряжение от нормальной деформации
plt.subplot(1, 2, 2)
plt.plot(eps_history, sigma, 'r-', linewidth=2, label=r'$\sigma(\varepsilon)$')
plt.plot(eps_history[n_steps_compression:], sigma[n_steps_compression:], 'g-', linewidth=3,
         label=r'Рост сжатия при сдвиге' + '\n' + r'(эффект дилатансии $\psi>0$)')
plt.title('Нормальные напряжения (Сжатие в отрицательной области)')
plt.xlabel(r'Нормальная деформация, $\varepsilon$')
plt.ylabel(r'Нормальное напряжение $\sigma$, МПа')
plt.grid(True)
plt.legend()

plt.tight_layout()
plt.show()
