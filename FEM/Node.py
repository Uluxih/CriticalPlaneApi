from ctypes import Union

import numpy as np


class Node:
    def __init__(self, coord: tuple[float, float, float],
                 load: tuple[float, float, float] = (0, 0, 0),
                 displ: tuple[0, 0, 0] = (0, 0, 0), bcond=[False, False, False]):
        """
        экземпляр узла. должен создавать из класса Problem.
                Args:
                    id: id
                    coord: координаты (x, y, z)
                    load: внешняя нагрузка (x, y, z)
                    displ: перемещения (x, y, z)
                    bcond: граничное условие
                """
        for name, value in zip(('coord', 'load', 'displ'), (coord, load, displ)):
            assert isinstance(value, tuple), f"{name} должен быть кортежем"
            assert len(value) == 3, f"{name} длина должна = 3"
        # assert isinstance(id, int), f"{id} должен быть int"

        self.num: int = -1
        self.coord = coord
        self.load = load
        self.displ = displ
        self.bcond = bcond

    def __str__(self):
        return f"{self.num}: x,y,z={self.coord}, displ={self.displ}, load={self.load}"

    def __repr__(self):
        return f"{self.num}: x,y,z={self.coord}"

    def set_displacement(self, ux: float = 0.0, uy: float = 0.0, uz: float = 0.0):
        """Установка перемещений узла"""
        self.displ = np.array([ux, uy, uz])
