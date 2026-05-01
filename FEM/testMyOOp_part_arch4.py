import numpy as np
import ParserMesh
import import_Vtk
import material as mt  # Добавлен импорт модуля материалов

# Имя файла сетки
fileName = 'part_arch4'
print(f'Loading 3D mesh: {fileName}.msh...')
mesh = ParserMesh.parse_msh_file('./mesh/' + fileName + '.msh')

# ==========================================
# 1. ЗАДАНИЕ ГРАНИЧНЫХ УСЛОВИЙ И НАГРУЗОК
# ==========================================
print('Assigning boundary conditions and nodal forces...')

# Закрепления (прямое обращение по индексу вместо dict_numToNodes)
nodes_to_bcond_list = [54, 55, 56, 57, 58, 59, 60, 61, 62, 81, 82, 83, 84, 85, 86, 87, 88, 89]
for i in nodes_to_bcond_list:
    mesh.nodes[i].bcond = [True, True, True]

# Нагрузки
nodes_to_load_list = [9, 10, 11, 12, 13, 14, 15, 16, 17]
for i in nodes_to_load_list:
    mesh.nodes[i].load = np.array([0.0, 0.0, -1.0])

# ==========================================
# 2. ПОВОРОТ ЛОКАЛЬНЫХ ОСЕЙ ЭЛЕМЕНТОВ
# ==========================================
print('Setting local axes for specific elements...')


def get_rotation_matrix_x(angle_deg):
    """Вспомогательная функция: матрица поворота вокруг оси X"""
    a = np.radians(angle_deg)
    c, s = np.cos(a), np.sin(a)
    return np.array([
        [1, 0, 0],
        [0, c, -s],
        [0, s, c]
    ])


# Группируем элементы по углам поворота для чистоты кода
rotations = {
    -30: [0, 2, 4, 6, 8, 10, 12, 14],
    30: [24, 25, 26, 27, 28, 29, 30, 31],
    -10: [1, 3, 5, 7, 9, 11, 13, 15],
    10: [16, 17, 18, 19, 20, 21, 22, 23]
}

for angle, elem_ids in rotations.items():
    rot_matrix = get_rotation_matrix_x(angle)
    for elemID in elem_ids:
        elem = mesh.elements[elemID]
        # Поворачиваем базис элемента (изначально это единичная матрица)
        elem.axesStress = rot_matrix @ elem.axesStress

# ==========================================
# 3. РЕШЕНИЕ СИСТЕМЫ (Сборка + Решатель)
# ==========================================
print('Solving linear system...')
u = mesh.solve_linear()

# ==========================================
# 4. ПОСТОБРАБОТКА И АНАЛИЗ
# ==========================================
print('Post-processing: calculating stresses and danger plates...')

# Инициализируем материал (при необходимости передайте нужные параметры в конструктор)
material_obj = mt.Material()

for i, elem in enumerate(mesh.elements):
    # Вычисляем напряжения и сразу переводим их в повернутые локальные оси
    elem.set_and_transform_stresses(elem.axesStress)

    # Запускаем проверку прочности по новому алгоритму (модуль criterion)
    is_danger = elem.check_strength(material_obj, mode='3D')

    # Если площадка опасна, извлекаем вектор нормали и записываем его в lmn
    if elem.danger_plate and elem.danger_plate.danger:
        details = elem.danger_plate.details

        # Ищем критерий, который показал наибольшее превышение прочности (максимальный f)
        max_f = -float('inf')
        best_n = None
        crit_name = ""

        for c_name, data in details.items():
            if data['f'] > max_f:
                max_f = data['f']
                best_n = data['n']
                crit_name = c_name

        # Явно записываем нормаль опасной площадки в атрибут lmn для совместимости с import_Vtk
        elem.danger_plate.lmn = best_n

        # Выводим информацию, добавив название сработавшего критерия
        print(
            f'  [!] Внимание: Элемент {elem.num} разрушен ({crit_name})! Нормаль lmn: {np.round(elem.danger_plate.lmn, 4)}')

# Экспорт результатов
print('Exporting to VTK...')
import_Vtk.create_detailed_vtk_file(mesh.nodes, mesh.elements, './res/Arch.vtk')

# Вывод контрольных значений
print('\n--- Результаты ---')
print(f'Displacements of node 7: {mesh.nodes[7].displ}')
print(f'Max displacement in model: {np.max(np.abs(u)):.6e}')
