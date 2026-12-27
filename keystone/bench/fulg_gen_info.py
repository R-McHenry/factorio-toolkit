"""The lanes of fulg_scrap.fk, for the benches (written by fulg_gen.py)."""
GOODS = [('iron-gear-wheel', 2), ('ice', 8), ('stone', 10), ('copper-cable', 12), ('holmium-ore', 14), ('low-density-structure', 16), ('solid-fuel', 18), ('concrete', 20), ('steel-plate', 22), ('battery', 24), ('processing-unit', 26), ('electronic-circuit', 28), ('plastic-bar', 30)]
RED = 6
def lane_row(i): return 35 + 7 * (i // 3) + 2 * (i % 3)
