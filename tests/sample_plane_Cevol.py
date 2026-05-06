import numpy as np
import matplotlib.pyplot as plt


class PlanePlasticityModel:
    def __init__(self, hardening_type='cohesion'):
        """
        hardening_type: 'friction' (исходный) или 'cohesion' (новый)
        """
        self.hardening_type = hardening_type

        # --- Упругие константы ---
        self.E_nn = 1000.0  # Нормальный модуль упругости (МПа)
        self.G_nt = 400.0  # Сдвиговый модуль упругости (МПа)

        # --- Параметры для упрочнения ТРЕНИЕМ (исходные) ---
        self.c_fixed = 2.0  # Фиксированное сцепление (МПа)
        self.mu_c = 0.6  # Предельный коэффициент трения
        self.A_mu = 0.005  # Константа скорости упрочнения трения

        # --- Параметры для упрочнения СЦЕПЛЕНИЕМ (новые) ---
        self.mu_fixed = 0.4  # Фиксированный коэффициент трения
        self.c_0 = 1.0  # Начальное сцепление (МПа) - предел упругости
        self.c_u = 4.0  # Предельное (максимальное) сцепление (МПа)
        self.A_c = 0.005  # Константа скорости упрочнения сцепления

        # --- Параметры пластического потенциала (Ур. 22) ---
        self.sigma_0 = 1.0  # Прочность на растяжение (МПа)
        self.eta_c = 0.7  # Параметр дилатансии

        # --- Переменные состояния ---
        self.sigma = 0.0  # Нормальное напряжение (Сжатие < 0)
        self.tau = 0.0  # Касательное напряжение
        self.kappa = 0.0  # Параметр упрочнения (накопленная пластическая сдвиговая деформация)

        self.eps_p = 0.0  # Пластическая нормальная деформация
        self.gamma_p = 0.0  # Пластическая сдвиговая деформация

    def get_friction_and_hardening(self):
        """Гиперболическое упрочнение трения (исходное)"""
        mu = self.mu_c * self.kappa / (self.A_mu + self.kappa)
        dmu_dkappa = self.mu_c * self.A_mu / ((self.A_mu + self.kappa) ** 2)
        return mu, dmu_dkappa

    def get_cohesion_and_hardening(self):
        """Гиперболическое упрочнение сцепления (новое)"""
        # Сцепление растет от c_0 до c_u
        c = self.c_0 + (self.c_u - self.c_0) * self.kappa / (self.A_c + self.kappa)
        dc_dkappa = (self.c_u - self.c_0) * self.A_c / ((self.A_c + self.kappa) ** 2)
        return c, dc_dkappa

    def yield_function(self, sigma, tau, mu, c):
        """Критерий Кулона-Мора. Для сжатия sigma отрицательная."""
        return tau + mu * sigma - c

    def integrate_step(self, d_eps, d_gamma):
        """Интегрирование шага деформации (явный метод Эйлера)"""
        # 1. Упругий предиктор
        sigma_trial = self.sigma + self.E_nn * d_eps
        tau_trial = self.tau + self.G_nt * d_gamma

        # Определяем текущие параметры прочности и модуль упрочнения H
        if self.hardening_type == 'friction':
            mu, dmu_dkappa = self.get_friction_and_hardening()
            c = self.c_fixed
            H = - (dmu_dkappa * self.sigma)  # H = - df/dkappa = - (dmu/dkappa * sigma)
        elif self.hardening_type == 'cohesion':
            mu = self.mu_fixed
            c, dc_dkappa = self.get_cohesion_and_hardening()
            H = dc_dkappa  # H = - df/dkappa = - (-dc/dkappa) = dc/dkappa
        else:
            raise ValueError("Неизвестный тип упрочнения")

        # 2. Проверка текучести
        f_trial = self.yield_function(sigma_trial, tau_trial, mu, c)

        if f_trial <= 0:
            self.sigma = sigma_trial
            self.tau = tau_trial
            return

        # 3. Пластическая коррекция
        df_dsigma = mu
        df_dtau = 1.0

        # Производные пластического потенциала (Ур. 22)
        dpsi_dtau = 1.0
        denom = self.sigma_0 - self.sigma
        if abs(denom) < 1e-8:
            dpsi_dsigma = -self.eta_c
        else:
            dpsi_dsigma = (self.tau / denom) - self.eta_c

        # Пластический множитель
        denominator = (df_dsigma * self.E_nn * dpsi_dsigma) + \
                      (df_dtau * self.G_nt * dpsi_dtau) + H

        if denominator <= 0:
            denominator = 1e-8
        d_lambda = f_trial / denominator

        # 4. Обновление деформаций
        d_eps_p = d_lambda * dpsi_dsigma
        d_gamma_p = d_lambda * dpsi_dtau

        self.eps_p += d_eps_p
        self.gamma_p += d_gamma_p
        self.kappa += abs(d_gamma_p)

        # 5. Обновление напряжений
        self.sigma = sigma_trial - self.E_nn * d_eps_p
        self.tau = tau_trial - self.G_nt * d_gamma_p


# ==========================================
# Симуляция: Комбинированное сжатие и сдвиг
# ==========================================

# Выбираем тип упрочнения: 'cohesion' (новое) или 'friction' (старое)
current_hardening = 'cohesion'
model = PlanePlasticityModel(hardening_type=current_hardening)

steps = 1500
d_gamma_step = 0.0001  # Шаг сдвиговой деформации
d_eps_step = -0.00003  # Шаг нормальной деформации (отрицательный = сжатие)

# Списки для сохранения истории
history_gamma_total = []
history_eps_total = []
history_tau = []
history_sigma = []
history_kappa = []
history_param = []  # Эволюция изменяемого параметра (mu или c)

history_sigma_elastic = []
elastic_sigma = 0.0
eps_total = 0.0
gamma_total = 0.0

for _ in range(steps):
    eps_total += d_eps_step
    gamma_total += d_gamma_step
    elastic_sigma += model.E_nn * d_eps_step

    model.integrate_step(d_eps_step, d_gamma_step)

    # Сохраняем изменяющийся параметр прочности для графика
    if model.hardening_type == 'friction':
        param_current, _ = model.get_friction_and_hardening()
    else:
        param_current, _ = model.get_cohesion_and_hardening()

    history_gamma_total.append(gamma_total)
    history_eps_total.append(eps_total)
    history_tau.append(model.tau)
    history_sigma.append(model.sigma)
    history_kappa.append(model.kappa)
    history_param.append(param_current)
    history_sigma_elastic.append(elastic_sigma)

# ==========================================
# Построение графиков
# ==========================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# График 1
ax1 = axes[0, 0]
ax1.plot(history_gamma_total, history_tau, 'b-', linewidth=2)
ax1.set_title(r'Касательное напряжение $\tau$ от сдвиговой деформации $\gamma$', fontsize=11)
ax1.set_xlabel(r'Полная сдвиговая деформация $\gamma$')
ax1.set_ylabel(r'Касательное напряжение $\tau$ (МПа)')
ax1.grid(True)

# График 2
ax2 = axes[0, 1]
ax2.plot(history_eps_total, history_sigma, 'r-', linewidth=2, label='Упруго-пластическая модель')
ax2.plot(history_eps_total, history_sigma_elastic, 'k--', linewidth=1, label='Чисто упругое поведение')
ax2.set_title(r'Нормальное напряжение $\sigma$ от нормальной деформации $\epsilon$', fontsize=11)
ax2.set_xlabel(r'Полная нормальная деформация $\epsilon$ (сжатие < 0)')
ax2.set_ylabel(r'Нормальное напряжение $\sigma$ (МПа)')
ax2.legend()
ax2.grid(True)

# График 3
ax3 = axes[1, 0]
ax3.plot(history_sigma, history_tau, 'g-', linewidth=2)
ax3.set_title('Траектория напряжений в пространстве $\sigma-\tau$', fontsize=11)
ax3.set_xlabel(r'Нормальное напряжение $\sigma$ (МПа)')
ax3.set_ylabel(r'Касательное напряжение $\tau$ (МПа)')
ax3.invert_xaxis()  # Сжатие (отрицательные значения) справа
ax3.grid(True)

# График 4: Эволюция законов упрочнения (адаптируется под выбранный режим)
ax4 = axes[1, 1]

if current_hardening == 'friction':
    label_param = r'Коэффициент трения $\mu(\kappa)$'
    ylabel_param = r'$\mu$'
    title_4 = 'Эволюция упрочнения: $\mu(\kappa)$ и $\kappa$'
else:
    label_param = r'Сцепление $c(\kappa)$'
    ylabel_param = r'$c$ (МПа)'
    title_4 = 'Эволюция упрочнения: $c(\kappa)$ и $\kappa$'

# Левая ось (параметр прочности)
ax4.plot(history_kappa, history_param, 'purple', linewidth=2, label=label_param)
ax4.set_xlabel(r'Накопленная пластическая деформация $\kappa$')
ax4.set_ylabel(ylabel_param, color='purple')
ax4.tick_params(axis='y', labelcolor='purple')
ax4.grid(True)

# Правая ось (kappa)
ax4_right = ax4.twinx()
ax4_right.plot(history_kappa, history_kappa, 'orange', linestyle='--', linewidth=1.5, alpha=0.6,
               label=r'$\kappa$ (сама эволюция)')
ax4_right.set_ylabel(r'$\kappa$', color='orange')
ax4_right.tick_params(axis='y', labelcolor='orange')

lines1, labels1 = ax4.get_legend_handles_labels()
lines2, labels2 = ax4_right.get_legend_handles_labels()
ax4.legend(lines1 + lines2, labels1 + labels2, loc='lower right')
ax4.set_title(title_4, fontsize=11)

plt.tight_layout()
plt.show()
