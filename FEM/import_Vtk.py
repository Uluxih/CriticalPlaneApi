import numpy as np
from Element import Element
from Node import Node

def create_detailed_vtk_file(nodes: list[Node], elements: list[Element], filename: str):
    """
    Создает расширенный VTK файл с результатами МКЭ.
    Поддерживает: hex8, penta6, tetra4.
    """
    # Сортируем узлы по номерам для согласованности
    sorted_nodes = sorted(nodes, key=lambda n: n.num)
    node_id_to_index = {node.num: idx for idx, node in enumerate(sorted_nodes)}

    # Соответствие типов элементов константам VTK
    vtk_types = {
        'hex8': 12,   # VTK_HEXAHEDRON
        'penta6': 13, # VTK_WEDGE
        'tetra4': 10  # VTK_TETRA
    }

    with open(filename, 'w') as f:
        # 1. ЗАГОЛОВОК
        f.write("# vtk DataFile Version 3.0\n")
        f.write("3D FEM Results\n")
        f.write("ASCII\n")
        f.write("DATASET UNSTRUCTURED_GRID\n\n")

        # 2. УЗЛЫ (POINTS)
        f.write(f"POINTS {len(nodes)} float\n")
        for node in sorted_nodes:
            f.write(f"{node.coord[0]:.6f} {node.coord[1]:.6f} {node.coord[2]:.6f}\n")
        f.write("\n")

        # 3. ЭЛЕМЕНТЫ (CELLS)
        total_data_size = sum(len(elem.nodes) + 1 for elem in elements)
        f.write(f"CELLS {len(elements)} {total_data_size}\n")
        for elem in elements:
            node_indices = [node_id_to_index[node.num] for node in elem.nodes]
            f.write(f"{len(elem.nodes)} " + " ".join(map(str, node_indices)) + "\n")
        f.write("\n")

        # 4. ТИПЫ ЭЛЕМЕНТОВ (CELL_TYPES)
        f.write(f"CELL_TYPES {len(elements)}\n")
        for elem in elements:
            # Используем прямое свойство element_type из обновленного класса
            f.write(f"{vtk_types[elem.element_type]}\n")
        f.write("\n")

        # 5. ДАННЫЕ В УЗЛАХ (POINT_DATA)
        f.write(f"POINT_DATA {len(nodes)}\n")
        f.write("VECTORS nodal_displacement float\n")
        for node in sorted_nodes:
            f.write(f"{node.displ[0]:.6e} {node.displ[1]:.6e} {node.displ[2]:.6e}\n")
        f.write("\n")

        # 6. ДАННЫЕ В ЭЛЕМЕНТАХ (CELL_DATA)
        f.write(f"CELL_DATA {len(elements)}\n")

        # 6.1 Тензоры напряжений
        f.write("TENSORS stress float\n")
        for elem in elements:
            s = elem.stressInAxesStress
            f.write(f"{s[0]:.6e} {s[3]:.6e} {s[5]:.6e}\n")
            f.write(f"{s[3]:.6e} {s[1]:.6e} {s[4]:.6e}\n")
            f.write(f"{s[5]:.6e} {s[4]:.6e} {s[2]:.6e}\n\n")

        # 6.2 Вектор нормали опасной площадки
        f.write("VECTORS dangPlate float\n")
        for elem in elements:
            if getattr(elem, 'danger_plate', None) is not None:
                # Быстрый перевод локального вектора в глобальную систему
                lmn_global = np.dot(elem.danger_plate.lmn, elem.axesStress)
                f.write(f"{lmn_global[0]:.6f} {lmn_global[1]:.6f} {lmn_global[2]:.6f}\n")
            else:
                f.write("0.000000 0.000000 0.000000\n")
        f.write("\n")

        # 6.3 Скаляр опасности (масштаб площадки)
        f.write("SCALARS scale_dang_plate float 1\n")
        f.write("LOOKUP_TABLE default\n")
        for elem in elements:
            danger = False
            if getattr(elem, 'danger_plate', None) is not None:
                danger = getattr(elem.danger_plate, 'danger', False)
            scale = 2.0 if danger else 0.1
            f.write(f"{scale:.6f}\n")
        f.write("\n")

        # 6.4 Локальные оси (X, Y, Z)
        axis_names = ['xAxis', 'yAxis', 'zAxis']
        for i, name in enumerate(axis_names):
            f.write(f"VECTORS {name} float\n")
            for elem in elements:
                vec = elem.axesStress[i]
                f.write(f"{vec[0]:.6f} {vec[1]:.6f} {vec[2]:.6f}\n")
            f.write("\n")
