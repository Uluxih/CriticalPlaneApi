import numpy as np
from scipy.sparse import lil_matrix, csr_matrix
from scipy.sparse.linalg import spsolve
from scipy import optimize


class Mesh:
    def __init__(self):
        self.nodes = []
        self.elements = []
        # self.cosines = CritPlane.generate_direction_cosines(30)

    @property
    def n_dof(self):
        """Общее количество степеней свободы (по 3 на узел)"""
        return len(self.nodes) * 3

    def add_node(self, node):
        node.num = len(self.nodes)
        self.nodes.append(node)

    def add_element(self, element):
        element.num = len(self.elements)
        self.elements.append(element)

    def set_nodal_displacements(self, U_global):
        """Раздает вектор перемещений по узлам"""
        for node in self.nodes:
            idx = node.num * 3
            node.set_displacement(*U_global[idx:idx + 3])

    def get_free_dofs(self):
        """Возвращает индексы незакрепленных степеней свободы"""
        free_dofs = []
        for node in self.nodes:
            idx = node.num * 3
            for i in range(3):
                if not node.bcond[i]:  # Если DOF НЕ закреплена
                    free_dofs.append(idx + i)
        return np.array(free_dofs)

    def assemble_system(self, U=None):
        """
        Универсальная сборка: возвращает K (касательную матрицу),
        F_int (внутренние силы) и F_ext (внешние силы).
        """
        if U is not None:
            self.set_nodal_displacements(U)

        # Используем LIL-матрицу для быстрой сборки, затем переведем в CSR
        K_global = lil_matrix((self.n_dof, self.n_dof))
        F_int = np.zeros(self.n_dof)
        F_ext = np.zeros(self.n_dof)

        # 1. Сборка внешних сил из узлов
        for node in self.nodes:
            if np.any(node.load != 0):
                idx = node.num * 3
                F_ext[idx:idx + 3] = node.load

        # 2. Сборка матрицы жесткости и внутренних сил
        for el in self.elements:
            # Получаем локальные матрицы элемента
            Ke = el.get_element_stiffness()  # В идеале el.get_tangent_stiffness() для нелинейки

            # Если U задано, считаем внутренние силы, иначе 0 (для линейной задачи)
            Fe_int = el.calculate_internal_forces() if U is not None else np.zeros(len(el.nodes) * 3)

            # Глобальные индексы степеней свободы элемента
            dofs = [node.num * 3 + i for node in el.nodes for i in range(3)]
            grid = np.ix_(dofs, dofs)  # Сетка индексов для быстрой вставки матрицы

            # Добавляем в глобальную систему
            K_global[grid] += Ke
            F_int[dofs] += Fe_int

        return K_global.tocsr(), F_int, F_ext

    def solve_linear(self):
        """Линейный решатель (прямое исключение)"""
        print("Запуск линейного решателя...")
        K, _, F_ext = self.assemble_system()
        free_dofs = self.get_free_dofs()

        # Вырезаем подматрицы только для свободных степеней свободы
        K_ff = K[np.ix_(free_dofs, free_dofs)]
        F_f = F_ext[free_dofs]

        # Решаем разреженную СЛАУ
        U_free = spsolve(K_ff, F_f)

        # Восстанавливаем полный вектор перемещений
        U_full = np.zeros(self.n_dof)
        U_full[free_dofs] = U_free

        self.set_nodal_displacements(U_full)
        print("Линейный расчет завершен.")
        return U_full

    def solve_nonlinear(self):
        """
        Нелинейный решатель с использованием готового scipy.optimize.root.
        Использует метод Ньютона-Крылова или гибридный метод.
        """
        print("Запуск нелинейного решателя (Scipy Root)...")
        free_dofs = self.get_free_dofs()

        def residual_and_jacobian(U_free):
            """Функция невязки: R = F_int - F_ext и Якобиан (матрица жесткости)"""
            # Восстанавливаем полный вектор с учетом нулей в закреплениях
            U_full = np.zeros(self.n_dof)
            U_full[free_dofs] = U_free

            # Собираем систему для текущих перемещений
            K, F_int, F_ext = self.assemble_system(U_full)

            # Невязка (Residual) для свободных DOF
            R = F_int[free_dofs] - F_ext[free_dofs]

            # Якобиан (касательная матрица) для свободных DOF
            J = K[np.ix_(free_dofs, free_dofs)].toarray()

            return R, J

        # Начальное приближение - нули
        U_guess = np.zeros(len(free_dofs))

        # Вызов готового решателя Scipy (method='hybr' использует Якобиан)
        sol = optimize.root(
            lambda u: residual_and_jacobian(u)[0],
            U_guess,
            jac=lambda u: residual_and_jacobian(u)[1],
            method='hybr',
            options={'xtol': 1e-6, 'disp': True}
        )

        if not sol.success:
            print("ВНИМАНИЕ: Нелинейный решатель не сошелся!", sol.message)

        # Применяем найденные перемещения
        U_full = np.zeros(self.n_dof)
        U_full[free_dofs] = sol.x
        self.set_nodal_displacements(U_full)

        print("Нелинейный расчет завершен.")
        return U_full
