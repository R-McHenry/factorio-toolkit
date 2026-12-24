"""What a wall costs to build, a tile of front, and what a wave takes from it. In raw units (scripts/bill.py): an ore, a coal, a stone
is 1, a fluid 0; energy is priced as the coal that would make it (4 MJ a lump)."""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.bill import item_value

REPAIR_HP = 600         # hit points a repair pack mends (see NOTES in README: 300 uses of 2)


@functools.lru_cache(None)
def value(item): return float(item_value(item))


def build(row): return sum(n * value(k) for k, n in row["placed"].items()) / row["w"]


def toll(row, stage_ammo):
    """{what: raw units} of one fight: things to put back, rounds, fire, energy, repair packs."""
    back = {k: v for k, v in row["lost"].items() if k != "land-mine"}
    out = {"replace": sum(n * value(k) for k, n in back.items()), "mines": row["lost"].get("land-mine", 0) * value("land-mine"),
           "ammo": row["mags"] * value(stage_ammo["gun-turret"]), "energy": row["MJ"] / 4, "repair": row["hurt"] / REPAIR_HP * value("repair-pack")}
    return out
