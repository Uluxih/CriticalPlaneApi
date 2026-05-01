import math
import numpy as np
from numpy.linalg import norm
from Node import Node

# Добавленные импорты для проверки прочности
from tensor import StressTensor
import criterion


class DangerPlateInfo:
    """Вспомогательный класс для хранения информации об опасной площадке эслемента"""

    def __init__(self, danger: bool):
        self.danger = danger
        # Дополнительно можно хранить векторы нормалей, коэффициенты использования и значения критериев
        self.details = {}


class Element:
    """
    Класс конечного элемента (КЭ).
    Отвечает за вычисление локальной матрицы жесткости, вектора внутренних сил
    и напряжений/деформаций в точках интегрирования.
    """

    def __init__(self, nodes: list[Node]):
        assert isinstance(nodes, list) and all(
            isinstance(n, Node) for n in nodes), "nodes должен быть списком объектов Node"
        self.nodes = nodes
        self.num = -1  # Назначается в Mesh

        # Определяем тип элемента один раз при создании
        self.element_type = self._determine_element_type()

        # Свойства материала (по умолчанию)
        self.E = 69.651e9  # 69.651 ГПа
        self.v = 0.3
        self.C = self._compute_elasticity_matrix(self.E, self.v)
        self.nonLinC = self.C.copy()  # Для нелинейных расчетов

        # Оси и тензоры
        self.axesStress = np.eye(3)  # Базис напряжений (единичная матрица 3x3)
        self.stressInAxesStress = np.zeros(6)  # [σxx, σyy, σzz, τxy, τyz, τzx]
        self.stressInGlobalAxes = np.zeros(6)
        self.strainInGlobalAxes = np.zeros(6)

        # Интеграция с CritPlane / criterion
        self.danger_plate = None
        self.plates = None

    def _determine_element_type(self) -> str:
        n = len(self.nodes)
        if n == 8:
            return 'hex8'
        elif n == 6:
            return 'penta6'
        elif n == 4:
            return 'tetra4'
        else:
            raise ValueError(f"Неизвестный тип элемента: {n} узлов")

    def _compute_elasticity_matrix(self, E: float, v: float) -> np.ndarray:
        """Формирует матрицу упругости (закон Гука для изотропного материала)"""
        coef = E / ((1.0 + v) * (1.0 - 2.0 * v))
        C = np.zeros((6, 6))
        C[0:3, 0:3] = coef * np.array([
            [1.0 - v, v, v],
            [v, 1.0 - v, v],
            [v, v, 1.0 - v]
        ])
        shear_modulus = coef * (1.0 - 2.0 * v) / 2.0
        C[3, 3] = C[4, 4] = C[5, 5] = shear_modulus
        return C

    def get_gauss_points(self) -> tuple[list, list]:
        """Возвращает локальные координаты точек Гаусса и их веса"""
        if self.element_type == 'hex8':
            a = 1 / math.sqrt(3)
            points = [
                [-a, -a, -a], [a, -a, -a], [a, a, -a], [-a, a, -a],
                [-a, -a, a], [a, -a, a], [a, a, a], [-a, a, a]
            ]
            weights = [1.0] * 8
        elif self.element_type == 'penta6':
            a = 1 / math.sqrt(3)
            points = [
                [-a, -a, -a], [a, -a, -a], [0, a, -a],
                [-a, -a, a], [a, -a, a], [0, a, a]
            ]
            weights = [1.0 / 3] * 6
        elif self.element_type == 'tetra4':
            points = [[0.25, 0.25, 0.25]]
            weights = [1.0 / 6]
        return points, weights

    def get_shape_func_derivatives(self, xi: float, eta: float, zeta: float) -> np.ndarray:
        """
        Возвращает матрицу производных функций формы [3 x N_nodes].
        Для hex8 использует точные аналитические формулы (в 100 раз быстрее численных).
        """
        if self.element_type == 'hex8':
            dN_dxi = 0.125 * np.array([
                -(1 - eta) * (1 - zeta), (1 - eta) * (1 - zeta), (1 + eta) * (1 - zeta), -(1 + eta) * (1 - zeta),
                -(1 - eta) * (1 + zeta), (1 - eta) * (1 + zeta), (1 + eta) * (1 + zeta), -(1 + eta) * (1 + zeta)
            ])
            dN_deta = 0.125 * np.array([
                -(1 - xi) * (1 - zeta), -(1 + xi) * (1 - zeta), (1 + xi) * (1 - zeta), (1 - xi) * (1 - zeta),
                -(1 - xi) * (1 + zeta), -(1 + xi) * (1 + zeta), (1 + xi) * (1 + zeta), (1 - xi) * (1 + zeta)
            ])
            dN_dzeta = 0.125 * np.array([
                -(1 - xi) * (1 - eta), -(1 + xi) * (1 - eta), -(1 + xi) * (1 + eta), -(1 - xi) * (1 + eta),
                (1 - xi) * (1 - eta), (1 + xi) * (1 - eta), (1 + xi) * (1 + eta), (1 - xi) * (1 + eta)
            ])
            return np.vstack([dN_dxi, dN_deta, dN_dzeta])
        else:
            # Запасной вариант - численное дифференцирование для других элементов
            h = 1e-6
            N_plus_xi = self._get_shape_func(xi + h, eta, zeta)
            N_minus_xi = self._get_shape_func(xi - h, eta, zeta)
            dN_dxi = (N_plus_xi - N_minus_xi) / (2 * h)
            # ... аналогично для eta и zeta (опущено для краткости, лучше тоже перевести на аналитику)
            raise NotImplementedError("Аналитические производные реализованы только для hex8")

    def _get_shape_func(self, xi, eta, zeta):
        """Вспомогательный метод для получения самих функций формы"""
        if self.element_type == 'hex8':
            return 0.125 * np.array([
                (1 - xi) * (1 - eta) * (1 - zeta), (1 + xi) * (1 - eta) * (1 - zeta),
                (1 + xi) * (1 + eta) * (1 - zeta), (1 - xi) * (1 + eta) * (1 - zeta),
                (1 - xi) * (1 - eta) * (1 + zeta), (1 + xi) * (1 - eta) * (1 + zeta),
                (1 + xi) * (1 + eta) * (1 + zeta), (1 - xi) * (1 + eta) * (1 + zeta)
            ])

    def get_B_and_J(self, xi: float, eta: float, zeta: float) -> tuple[np.ndarray, np.ndarray]:
        """
        Вычисляет матрицу градиентов (B) и матрицу Якоби (J) в локальной точке.
        """
        dN_dlocal = self.get_shape_func_derivatives(xi, eta, zeta)
        nodes_coords = np.array([node.coord for node in self.nodes])

        J = dN_dlocal @ nodes_coords
        invJ = np.linalg.inv(J)
        dN_dglobal = invJ @ dN_dlocal  # Производные по X, Y, Z

        n_nodes = len(self.nodes)
        B = np.zeros((6, n_nodes * 3))

        for i in range(n_nodes):
            dN_dx, dN_dy, dN_dz = dN_dglobal[:, i]
            col = i * 3

            B[0, col] = dN_dx
            B[1, col + 1] = dN_dy
            B[2, col + 2] = dN_dz

            B[3, col] = dN_dy;
            B[3, col + 1] = dN_dx
            B[4, col + 1] = dN_dz;
            B[4, col + 2] = dN_dy
            B[5, col] = dN_dz;
            B[5, col + 2] = dN_dx

        return B, J

    def update_material_stiffness(self) -> np.ndarray:
        """
        Обновляет матрицу упругости с учетом повреждений.
        """
        if self.danger_plate is not None and getattr(self.danger_plate, 'danger', False):
            # Если пластина в опасности, снижаем жесткость (упрощенная логика из оригинала)
            self.nonLinC = self.C * 0.1
        else:
            self.nonLinC = self.C
        return self.nonLinC

    def get_element_stiffness(self) -> np.ndarray:
        """
        Вычисляет локальную матрицу жесткости элемента (Ke).
        Ke = ∫ B^T * D * B * det(J) dV
        """
        D_matrix = self.update_material_stiffness()
        gauss_points, weights = self.get_gauss_points()

        dof = len(self.nodes) * 3
        K_element = np.zeros((dof, dof))

        for (xi, eta, zeta), w in zip(gauss_points, weights):
            B, J = self.get_B_and_J(xi, eta, zeta)
            detJ = np.linalg.det(J)

            # K += w * B.T * D * B * detJ
            K_element += w * detJ * (B.T @ D_matrix @ B)

        self.Ke = K_element
        return K_element

    def calculate_internal_forces(self, u_elem=None) -> np.ndarray:
        """
        Вычисляет вектор внутренних сил элемента.
        Если u_elem не передан, берет перемещения из узлов.
        """
        if u_elem is None:
            u_elem = np.concatenate([node.displ for node in self.nodes])

        gauss_points, weights = self.get_gauss_points()
        r_int = np.zeros(len(self.nodes) * 3)

        D_matrix = self.update_material_stiffness()
        self.gauss_stresses, self.gauss_strains = [], []

        for (xi, eta, zeta), w in zip(gauss_points, weights):
            B, J = self.get_B_and_J(xi, eta, zeta)
            detJ = np.linalg.det(J)

            strain = B @ u_elem
            stress = D_matrix @ strain

            self.gauss_strains.append(strain)
            self.gauss_stresses.append(stress)

            # R_int += w * B.T * stress * detJ
            r_int += w * detJ * (B.T @ stress)

        return r_int

    def get_stress_strain_at_center(self) -> tuple[np.ndarray, np.ndarray]:
        """Возвращает напряжения и деформации в центре элемента в глобальных осях"""
        center = {
            'hex8': (0.0, 0.0, 0.0),
            'penta6': (1 / 3, 1 / 3, 0.0),
            'tetra4': (0.25, 0.25, 0.25)
        }[self.element_type]

        u_elem = np.concatenate([node.displ for node in self.nodes])
        B_center, _ = self.get_B_and_J(*center)

        strain_center = B_center @ u_elem
        stress_center = self.update_material_stiffness() @ strain_center

        self.stressInGlobalAxes = stress_center
        self.strainInGlobalAxes = strain_center
        return stress_center, strain_center

    # ==========================================
    # ИНТЕГРАЦИЯ ПРОВЕРКИ ПРОЧНОСТИ (CRITERION)
    # ==========================================
    def check_strength(self, material_obj, mode='3D') -> bool:
        """
        Выполняет проверку прочности элемента с использованием модуля criterion.py.
        Обновляет атрибут self.danger_plate.
        Возвращает True, если элемент разрушен (выполнен хотя бы один критерий).
        """
        # 1. Берем напряжения элемента (они уже вычислены и повернуты в локальные оси
        #    благодаря вызову set_and_transform_stresses в основном скрипте)
        # Формат вектора: [σxx, σyy, σzz, τxy, τyz, τzx]
        s = self.stressInAxesStress

        # 2. Создаем объект StressTensor, передавая 6 компонент напряжений по отдельности
        st = StressTensor(s[0], s[1], s[2], s[3], s[4], s[5])

        # 3. Вызываем функции проверки из модуля criterion
        f_shear, n_shear, util_shear = criterion.find_critical_plane_shear(st, material_obj, mode)
        f_tens, n_tens, util_tens = criterion.find_critical_plane_tensile(st, material_obj, mode)
        f_comp, n_comp, util_comp = criterion.find_critical_plane_compression(st, material_obj, mode)

        # 4. Определяем состояние: элемент разрушен, если значение хотя бы одного критерия > 0
        is_danger = (f_shear > 0) or (f_tens > 0) or (f_comp > 0)

        # 5. Сохраняем результаты в self.danger_plate
        self.danger_plate = DangerPlateInfo(is_danger)
        self.danger_plate.details = {
            'shear': {'f': f_shear, 'n': n_shear, 'utilization': util_shear},
            'tensile': {'f': f_tens, 'n': n_tens, 'utilization': util_tens},
            'compression': {'f': f_comp, 'n': n_comp, 'utilization': util_comp}
        }

        return is_danger

    def set_and_transform_stresses(self, new_axes: np.ndarray) -> np.ndarray:
        """
        Преобразует тензор напряжений из глобальной в новую (локальную) систему координат.
        new_axes: матрица 3x3, где строки (или столбцы) - новые базисные векторы.
        """
        stress_global, _ = self.get_stress_strain_at_center()

        # Проверка ортогональности (упрощенная и более надежная)
        if not np.allclose(new_axes @ new_axes.T, np.eye(3), atol=1e-5):
            raise ValueError("Векторы новой системы координат не ортогональны или не нормированы")

        # Перевод вектора Фойгта в тензор 3x3
        sg = stress_global
        stress_tensor = np.array([
            [sg[0], sg[3], sg[5]],
            [sg[3], sg[1], sg[4]],
            [sg[5], sg[4], sg[2]]
        ])

        # Трансформация: σ' = R^T * σ * R
        R = np.column_stack(new_axes)
        stress_tensor_new = R.T @ stress_tensor @ R

        # Обратно в вектор Фойгта
        stn = stress_tensor_new
        self.stressInAxesStress = np.array([stn[0, 0], stn[1, 1], stn[2, 2], stn[0, 1], stn[1, 2], stn[0, 2]])
        self.axesStress = new_axes

        return self.stressInAxesStress

    def calculate_principal_stresses(self, stress_vector: np.ndarray) -> np.ndarray:
        """Вычисляет главные напряжения (собственные значения тензора)"""
        s = stress_vector
        stress_tensor = np.array([
            [s[0], s[3], s[5]],
            [s[3], s[1], s[4]],
            [s[5], s[4], s[2]]
        ])
        eigenvalues, _ = np.linalg.eigh(stress_tensor)
        return np.sort(eigenvalues)[::-1]  # Сортировка по убыванию

    def calculate_stress_invariants(self, stress_vector: np.ndarray) -> dict:
        """Вычисляет инварианты тензора напряжений I1, I2, I3"""
        s = stress_vector
        stress_tensor = np.array([
            [s[0], s[3], s[5]],
            [s[3], s[1], s[4]],
            [s[5], s[4], s[2]]
        ])

        I1 = np.trace(stress_tensor)
        I2 = 0.5 * (I1 ** 2 - np.trace(stress_tensor @ stress_tensor))
        I3 = np.linalg.det(stress_tensor)

        return {'I1': I1, 'I2': I2, 'I3': I3}

    def __str__(self):
        return f"Элемент №{self.num} ({self.element_type})"

    def get_element_type(self) -> str:
        """Возвращает тип элемента (для совместимости с import_Vtk)"""
        return self.element_type