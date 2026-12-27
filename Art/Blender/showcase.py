"""Picture of the buildings together as a small island. Not used by the game. python showcase.py out.png [width height]"""
import sys
from cute import *
from buildings import BUILDINGS, FAN_AT, SCALE, R, sails
from preview import shoot

TILES = {(0, 0): "SM_TastingRoom", (1, -1): "SM_WorkerHouse", (1, 0): "SM_TankHall", (0, 1): "SM_BarrelCellar", (0, -1): "SM_Bees", (-1, 0): "SM_Nursery", (-1, 1): "SM_SheepPen",
         (2, -1): "SM_Chapel", (2, -2): "SM_WindMachine", (1, 1): "SM_TractorBarn", (2, 0): "SM_WaterTower", (-1, 2): "SM_Solar", (-1, -1): "SM_Fountain", (0, 2): "SM_WeatherStation", (1, -2): "SM_Market", (0, -2): "SM_Orchard", (3, -1): "SM_Castle"}

if __name__ == "__main__":
    out, w, h = sys.argv[1], *(map(int, sys.argv[2:4]) if len(sys.argv) > 3 else (1600, 1000)); models = []
    for (q, r), name in TILES.items():
        at = (18 * q, 20.785 * (r + q / 2)); m = BUILDINGS[name]()
        if name == "SM_WindMachine": m.merge(sails(), FAN_AT, rot(20, 0, 0))
        g = ground(); [stones_path(g, *(p for p in hex_edge(i, 0.1)), R(i), 0.9) for i in range(6)]
        models += [(Mesh("t").merge(m, scale=SCALE), at), (g, at)]
    sea = Mesh("sea"); sea.add([[-400, -400, -1.2], [400, -400, -1.2], [400, 400, -1.2], [-400, 400, -1.2]], [[0, 1, 2, 3]], "WaterCute"); models.append((sea, (0, 0)))
    shoot(models, out, (9, 6, 0), 178, 24, 42, (w, h), 16, None, 240)
