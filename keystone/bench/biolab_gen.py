"""Writes the biolab segment: keystone/blocks/ents/biolab_seg.ent and biolab_segm.ent (the same with four modules).
python3.12 keystone/bench/biolab_gen.py      The geometry is described at the head of blocks/biolabs.fk."""
import os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 5 = defines.inventory.lab_modules (asked of the game)
MODS = """items='[{"id":{"name":"$module"},"items":{"in_inventory":[{"inventory":INV,"stack":0},{"inventory":INV,"stack":1},{"inventory":INV,"stack":2},{"inventory":INV,"stack":3}]}}]'"""
INV = int(os.environ.get("LAB_INV", "3"))

def seg(mods):
    L, used = [], {}
    def put(name, x, y, rest="", size=1, label=None):
        for i in range(size):
            for j in range(size):
                c = (x - size // 2 + i, y - size // 2 + j)
                assert c not in used, (c, used[c], name); used[c] = name
        L.append(f"{label + ': ' if label else ''}{name} {x},{y} {rest}".rstrip())
    B, U = "$belt", "$under"
    for y in (0, 1, 11, 12):
        for x in range(7): put(B, x, y, "E")
    for y in (2, 10):                                   # the near belts dip under the far belts' hands
        put(B, 0, y, "E"); put(U, 1, y, "E ug=in"); put(U, 3, y, "E ug=out")
        for x in (4, 5, 6): put(B, x, y, "E")
    put("long-handed-inserter", 2, 2, "N"); put("long-handed-inserter", 2, 10, "S")      # from rows 0 and 12
    put("long-handed-inserter", 1, 3, "N"); put("long-handed-inserter", 1, 9, "S")       # from rows 1 and 11
    put("inserter", 4, 3, "N"); put("inserter", 4, 9, "S")                               # from rows 2 and 10
    put("biolab", 2, 6, MODS.replace("INV", str(INV)) if mods else "", size=5, label="lab")
    # rot: out of the lab, and off the end of row 2 (the only belt that carries packs that rot), into one chest
    put("inserter", 5, 4, "W filter=spoilage", label="trash")
    put("inserter", 6, 3, "N filter=spoilage", label="sweep")
    put("active-provider-chest", 6, 4, label="rot")
    put("medium-electric-pole", 3, 3, label="pn"); put("medium-electric-pole", 3, 9, label="ps")
    return L

for f, mods in (("biolab_seg.ent", False), ("biolab_segm.ent", True)):
    open(os.path.join(K, "blocks", "ents", f), "w").write("# written by bench/biolab_gen.py: one biolab, 7 x 13\n" + "\n".join(seg(mods)) + "\n")
print("written")
