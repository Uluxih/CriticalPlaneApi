from Mesh import Mesh
from Node import Node
from Element import Element


# def parse_mesh_file(file_path: str) -> Mesh:
#     """
#     Парсит файл в формате MESH и создает экземпляр класса Mesh
#
#     Parameters:
#     -----------
#     file_path : str
#         Путь к файлу .mesh
#
#     Returns:
#     --------
#     mesh : Mesh
#         Экземпляр класса Mesh с узлами и элементами
#     """
#     mesh = Mesh()
#
#     with open(file_path, 'r') as file:
#         lines = file.readlines()
#
#     # Удаляем комментарии и пустые строки
#     lines = [line.split('//')[0].strip() for line in lines if line.strip() and not line.strip().startswith('//')]
#
#     i = 0
#     while i < len(lines):
#         line = lines[i].upper()
#
#         if line.startswith('MESH'):
#             # Начало описания сетки
#             i += 1
#
#         elif line.startswith('DIMENSION'):
#             # Размерность (должна быть 3)
#             dimension = int(lines[i + 1])
#             if dimension != 3:
#                 raise ValueError(f"Поддерживается только 3D, получено: {dimension}")
#             i += 2
#
#         elif line.startswith('VERTICES'):
#             # Раздел вершин (узлов)
#             vertices_count = int(lines[i + 1])
#             i += 2
#
#             nodes = []
#             for j in range(vertices_count):
#                 if i + j >= len(lines):
#                     raise ValueError("Недостаточно данных для вершин")
#
#                 parts = lines[i + j].split()
#                 if len(parts) < 4:
#                     raise ValueError(f"Неверный формат вершины: {lines[i + j]}")
#
#                 # Координаты (x, y, z) и reference (игнорируем)
#                 x, y, z = map(float, parts[:3])
#                 nodes.append((x, y, z))
#
#             # Добавляем узлы в сетку
#             for coord in nodes:
#                 node = Node(coord)
#                 mesh.add_node(node)
#
#             i += vertices_count
#
#         elif line.startswith('TETRAHEDRA'):
#             # Раздел тетраэдров (преобразуем в гексаэдры или игнорируем)
#             tetra_count = int(lines[i + 1])
#             i += 2
#
#             # Пропускаем тетраэдры, так как нужны гексаэдры
#             i += tetra_count
#
#         elif line.startswith('HEXAHEDRA'):
#             # Раздел гексаэдров
#             hexa_count = int(lines[i + 1])
#             i += 2
#
#             for j in range(hexa_count):
#                 if i + j >= len(lines):
#                     raise ValueError("Недостаточно данных для гексаэдров")
#
#                 parts = lines[i + j].split()
#                 if len(parts) < 9:
#                     raise ValueError(f"Неверный формат гексаэдра: {lines[i + j]}")
#
#                 # Номера узлов (индексы начинаются с 1 в MESH формате)
#                 node_indices = list(map(int, parts[:8]))
#                 # reference (игнорируем)
#
#                 # Получаем узлы по их номерам
#                 element_nodes = []
#                 for idx in node_indices:
#                     # MESH формат использует 1-based индексацию
#                     if idx - 1 not in mesh.dict_numToNodes:
#                         raise ValueError(f"Узел {idx} не найден")
#                     element_nodes.append(mesh.dict_numToNodes[idx - 1])
#
#                 # Создаем элемент
#                 element = Element(element_nodes)
#                 mesh.add_element(element)
#
#             i += hexa_count
#
#         elif line.startswith('END'):
#             # Конец файла
#             break
#
#         else:
#             # Неизвестная секция, пропускаем
#             i += 1
#
#     return mesh

from Mesh import Mesh
from Node import Node
from Element import Element


def parse_mesh_file(file_path: str) -> Mesh:
    """
    Парсит файл в формате MESH и создает экземпляр класса Mesh
    с поддержкой различных типов элементов (hex8, penta6, tetra4)

    Parameters:
    -----------
    file_path : str
        Путь к файлу .mesh

    Returns:
    --------
    mesh : Mesh
        Экземпляр класса Mesh с узлами и элементами
    """
    mesh = Mesh()

    with open(file_path, 'r') as file:
        lines = file.readlines()

    # Удаляем комментарии и пустые строки
    lines = [line.split('//')[0].strip() for line in lines if line.strip() and not line.strip().startswith('//')]

    i = 0
    while i < len(lines):
        line = lines[i].upper()

        if line.startswith('MESH'):
            # Начало описания сетки
            i += 1

        elif line.startswith('DIMENSION'):
            # Размерность (должна быть 3)
            dimension = int(lines[i + 1])
            if dimension != 3:
                raise ValueError(f"Поддерживается только 3D, получено: {dimension}")
            i += 2

        elif line.startswith('VERTICES'):
            # Раздел вершин (узлов)
            vertices_count = int(lines[i + 1])
            i += 2

            nodes = []
            for j in range(vertices_count):
                if i + j >= len(lines):
                    raise ValueError("Недостаточно данных для вершин")

                parts = lines[i + j].split()
                if len(parts) < 4:
                    raise ValueError(f"Неверный формат вершины: {lines[i + j]}")

                # Координаты (x, y, z) и reference (игнорируем)
                x, y, z = map(float, parts[:3])
                nodes.append((x, y, z))

            # Добавляем узлы в сетку
            for coord in nodes:
                node = Node(coord)
                mesh.add_node(node)

            i += vertices_count

        elif line.startswith('TETRAHEDRA'):
            # Раздел тетраэдров (tetra4)
            tetra_count = int(lines[i + 1])
            i += 2

            for j in range(tetra_count):
                if i + j >= len(lines):
                    raise ValueError("Недостаточно данных для тетраэдров")

                parts = lines[i + j].split()
                if len(parts) < 5:
                    raise ValueError(f"Неверный формат тетраэдра: {lines[i + j]}")

                # Номера узлов (индексы начинаются с 1 в MESH формате)
                node_indices = list(map(int, parts[:4]))
                # reference (игнорируем)

                # Получаем узлы по их номерам
                element_nodes = []
                for idx in node_indices:
                    # MESH формат использует 1-based индексацию
                    if idx - 1 not in mesh.dict_numToNodes:
                        raise ValueError(f"Узел {idx} не найден")
                    element_nodes.append(mesh.dict_numToNodes[idx - 1])

                # Создаем элемент типа tetra4
                element = Element(element_nodes)
                element.element_type = 'tetra4'  # Устанавливаем тип элемента
                mesh.add_element(element)

            i += tetra_count

        elif line.startswith('PRISMS') or line.startswith('PENTAHEDRA'):
            # Раздел призм (penta6)
            prism_count = int(lines[i + 1])
            i += 2

            for j in range(prism_count):
                if i + j >= len(lines):
                    raise ValueError("Недостаточно данных для призм")

                parts = lines[i + j].split()
                if len(parts) < 7:
                    raise ValueError(f"Неверный формат призмы: {lines[i + j]}")

                # Номера узлов (индексы начинаются с 1 в MESH формате)
                node_indices = list(map(int, parts[:6]))
                # reference (игнорируем)

                # Получаем узлы по их номерам
                element_nodes = []
                for idx in node_indices:
                    # MESH формат использует 1-based индексацию
                    if idx - 1 not in mesh.dict_numToNodes:
                        raise ValueError(f"Узел {idx} не найден")
                    element_nodes.append(mesh.dict_numToNodes[idx - 1])

                # Создаем элемент типа penta6
                element = Element(element_nodes)
                element.element_type = 'penta6'  # Устанавливаем тип элемента
                mesh.add_element(element)

            i += prism_count

        elif line.startswith('HEXAHEDRA'):
            # Раздел гексаэдров (hex8)
            hexa_count = int(lines[i + 1])
            i += 2

            for j in range(hexa_count):
                if i + j >= len(lines):
                    raise ValueError("Недостаточно данных для гексаэдров")

                parts = lines[i + j].split()
                if len(parts) < 9:
                    raise ValueError(f"Неверный формат гексаэдра: {lines[i + j]}")

                # Номера узлов (индексы начинаются с 1 в MESH формате)
                node_indices = list(map(int, parts[:8]))
                # reference (игнорируем)

                # Получаем узлы по их номерам
                element_nodes = []
                for idx in node_indices:
                    # MESH формат использует 1-based индексацию
                    if idx - 1 not in mesh.dict_numToNodes:
                        raise ValueError(f"Узел {idx} не найден")
                    element_nodes.append(mesh.dict_numToNodes[idx - 1])

                # Создаем элемент типа hex8
                element = Element(element_nodes)
                element.element_type = 'hex8'  # Устанавливаем тип элемента
                mesh.add_element(element)

            i += hexa_count

        elif line.startswith('END'):
            # Конец файла
            break

        else:
            # Неизвестная секция, пропускаем
            i += 1

    return mesh


from Mesh import Mesh
from Node import Node
from Element import Element

from Mesh import Mesh
from Node import Node
from Element import Element

from Mesh import Mesh
from Node import Node
from Element import Element


def parse_msh_file(file_path: str) -> Mesh:
    """
    Парсит файл в формате MSH (Gmsh) и создает экземпляр класса Mesh
    с поддержкой различных типов элементов. Обрабатывает оба формата:
    с разделами $Nodes/$Elements и упрощенный формат.
    """
    mesh = Mesh()

    with open(file_path, 'r') as file:
        lines = file.readlines()

    # Удаляем пустые строки и пробелы
    lines = [line.strip() for line in lines if line.strip()]

    i = 0
    nodes_dict = {}  # Словарь для хранения узлов по их тегам

    # Проверяем, какой формат файла
    has_sections = any(line.startswith('$') for line in lines)

    if has_sections:
        # Формат с разделами $Nodes, $Elements и т.д.
        return parse_msh_with_sections(lines, mesh, nodes_dict)
    else:
        # Упрощенный формат (как в вашем примере)
        return parse_msh_simple_format(lines, mesh)


def parse_msh_with_sections(lines, mesh, nodes_dict):
    """Парсит .msh файл с разделами $Nodes, $Elements"""
    i = 0
    while i < len(lines):
        line = lines[i]

        if line.startswith('$MeshFormat'):
            i = skip_section(lines, i, '$EndMeshFormat')

        elif line.startswith('$Nodes'):
            i, nodes_dict = parse_nodes_section(lines, i, mesh)

        elif line.startswith('$Elements'):
            i = parse_elements_section(lines, i, mesh, nodes_dict)

        elif line.startswith('$PhysicalNames') or line.startswith('$Entities'):
            i = skip_section(lines, i, '$End' + line[1:])

        else:
            i += 1

    return mesh


def parse_msh_simple_format(lines, mesh):
    """Парсит упрощенный .msh формат (без разделов $)"""
    i = 0
    nodes_dict = {}

    # Ищем начало узлов - строка с количеством узлов
    while i < len(lines):
        if lines[i].isdigit():
            num_nodes = int(lines[i])
            i += 1
            break
        i += 1

    if i >= len(lines):
        raise ValueError("Не найдено количество узлов")

    # Читаем узлы
    for node_idx in range(num_nodes):
        if i >= len(lines):
            raise ValueError(f"Недостаточно узлов: ожидалось {num_nodes}, получено {node_idx}")

        parts = lines[i].split()
        if len(parts) < 4:  # номер + x, y, z
            raise ValueError(f"Неверный формат узла: {lines[i]}")

        try:
            node_tag = int(parts[0])
            x, y, z = map(float, parts[1:4])

            node = Node((x, y, z))
            nodes_dict[node_tag] = node
            mesh.add_node(node)

            i += 1
        except (ValueError, IndexError) as e:
            raise ValueError(f"Ошибка парсинга узла {i + 1}: {e}")

    # Ищем элементы - следующее число после узлов
    while i < len(lines):
        if lines[i].isdigit():
            num_elements = int(lines[i])
            i += 1
            break
        i += 1

    if i >= len(lines):
        print("Предупреждение: не найдены элементы в файле")
        return mesh

    # Читаем элементы
    elements_read = 0
    while elements_read < num_elements and i < len(lines):
        parts = lines[i].split()

        if not parts:
            i += 1
            continue

        # Определяем тип элемента по количеству узлов
        num_parts = len(parts)
        element_type_map = {
            5: 'tetra4',  # номер + 4 узла
            9: 'hex8',  # номер + 8 узлов
            7: 'penta6',  # номер + 6 узлов
            6: 'pyramid5',  # номер + 5 узлов
            2: 'point1',  # номер + 1 узел
        }

        if num_parts not in element_type_map:
            print(f"Пропускаем неизвестный элемент с {num_parts - 1} узлами: {lines[i]}")
            i += 1
            elements_read += 1
            continue

        elem_name = element_type_map[num_parts]
        num_nodes = num_parts - 1

        try:
            # Номера узлов (первое число - тег элемента, остальные - узлы)
            node_indices = list(map(int, parts[1:1 + num_nodes]))

            # Получаем узлы по их тегам
            element_nodes = []
            for idx in node_indices:
                if idx not in nodes_dict:
                    raise ValueError(f"Узел {idx} не найден для элемента {parts[0]}")
                element_nodes.append(nodes_dict[idx])

            # Создаем элемент
            element = Element(element_nodes)
            element.element_type = elem_name
            mesh.add_element(element)

            elements_read += 1
            i += 1

        except (ValueError, IndexError) as e:
            raise ValueError(f"Ошибка парсинга элемента {elements_read + 1}: {e}")

    return mesh


def parse_nodes_section(lines, i, mesh):
    """Парсит раздел $Nodes"""
    i += 1
    if i >= len(lines):
        raise ValueError("Неожиданный конец файла в разделе Nodes")

    nodes_dict = {}

    # Проверяем формат: новый (с entity blocks) или старый
    if ' ' in lines[i] and len(lines[i].split()) >= 4:
        # Новый формат с entity blocks
        node_info = lines[i].split()
        num_entity_blocks = int(node_info[0])
        total_nodes = int(node_info[1])
        i += 1

        nodes_read = 0
        for _ in range(num_entity_blocks):
            if i >= len(lines):
                raise ValueError("Недостаточно данных для блоков узлов")

            block_info = lines[i].split()
            if len(block_info) < 4:
                raise ValueError("Неверный формат блока узлов")

            num_nodes_in_block = int(block_info[3])
            i += 1

            # Читаем теги узлов
            node_tags = []
            for _ in range(num_nodes_in_block):
                if i >= len(lines):
                    raise ValueError("Недостаточно тегов узлов")
                node_tags.append(int(lines[i]))
                i += 1

            # Читаем координаты
            for j in range(num_nodes_in_block):
                if i >= len(lines):
                    raise ValueError("Недостаточно координат узлов")

                coords = lines[i].split()
                if len(coords) < 3:
                    raise ValueError(f"Неверный формат координат: {lines[i]}")

                x, y, z = map(float, coords[:3])
                node_tag = node_tags[j]

                node = Node((x, y, z))
                nodes_dict[node_tag] = node
                mesh.add_node(node)

                i += 1
                nodes_read += 1
    else:
        # Старый формат (просто список узлов)
        total_nodes = int(lines[i])
        i += 1

        for node_idx in range(total_nodes):
            if i >= len(lines):
                raise ValueError(f"Недостаточно узлов: ожидалось {total_nodes}, получено {node_idx}")

            parts = lines[i].split()
            if len(parts) < 4:
                raise ValueError(f"Неверный формат узла: {lines[i]}")

            node_tag = int(parts[0])
            x, y, z = map(float, parts[1:4])

            node = Node((x, y, z))
            nodes_dict[node_tag] = node
            mesh.add_node(node)

            i += 1

    # Проверяем конец раздела
    if i >= len(lines) or not lines[i].startswith('$EndNodes'):
        raise ValueError("Ожидался $EndNodes")

    return i + 1, nodes_dict


def parse_elements_section(lines, i, mesh, nodes_dict):
    """Парсит раздел $Elements"""
    i += 1
    if i >= len(lines):
        raise ValueError("Неожиданный конец файла в разделе Elements")

    total_elements = int(lines[i])
    i += 1

    for elem_idx in range(total_elements):
        if i >= len(lines):
            raise ValueError(f"Недостаточно элементов: ожидалось {total_elements}, получено {elem_idx}")

        parts = lines[i].split()
        if len(parts) < 4:  # минимум: тег, тип, физическая_метка, хотя бы один узел
            print(f"Пропускаем некорректный элемент: {lines[i]}")
            i += 1
            continue

        try:
            # Формат: element_tag element_type physical_tag node1 node2 ... nodeN
            element_tag = int(parts[0])
            element_type = int(parts[1])
            physical_tag = int(parts[2])
            node_indices = list(map(int, parts[3:]))

            # Определяем тип элемента Gmsh
            element_type_map = {
                4: ('tetra4', 4),  # 4-node tetrahedron
                5: ('hex8', 8),  # 8-node hexahedron
                6: ('penta6', 6),  # 6-node prism (ваш случай!)
                7: ('pyramid5', 5),  # 5-node pyramid
                15: ('point1', 1),  # 1-node point
            }

            if element_type not in element_type_map:
                print(f"Пропускаем неизвестный тип элемента {element_type}: {lines[i]}")
                i += 1
                continue

            elem_name, expected_nodes = element_type_map[element_type]

            if len(node_indices) != expected_nodes:
                print(
                    f"Несоответствие количества узлов для элемента {element_tag}: ожидалось {expected_nodes}, получено {len(node_indices)}")
                i += 1
                continue

            # Получаем узлы по их тегам
            element_nodes = []
            for idx in node_indices:
                if idx not in nodes_dict:
                    raise ValueError(f"Узел {idx} не найден для элемента {element_tag}")
                element_nodes.append(nodes_dict[idx])

            # Создаем элемент
            element = Element(element_nodes)
            element.element_type = elem_name
            mesh.add_element(element)

            i += 1

        except (ValueError, IndexError) as e:
            print(f"Ошибка парсинга элемента {elem_idx + 1}: {e}, строка: {lines[i]}")
            i += 1

    # Проверяем конец раздела
    if i >= len(lines) or not lines[i].startswith('$EndElements'):
        raise ValueError("Ожидался $EndElements")

    return i + 1


def skip_section(lines, i, end_marker):
    """Пропускает раздел до указанного маркера конца"""
    i += 1
    while i < len(lines) and not lines[i].startswith(end_marker):
        i += 1
    if i < len(lines) and lines[i].startswith(end_marker):
        i += 1
    return i