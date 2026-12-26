"""M11b: purple science north of the smelters (m11b.fk), on h17.json; two splitters on the ore belts beside it."""
from base import *
PORTS = [(150, -72), (104, -72), (58, -63), (32, -103)]
ent("m11b_ports", [f"p{i}: roboport {x},{y}" for i, (x, y) in enumerate(PORTS)])
if __name__ == "__main__":
    others = [(read_layout(os.path.join(OUT, n + ".fkp")), (0, 0)) for n in ("m11a", "m11a_gp", "m11a_mine", "m11a_frame", "m11a_ports")]
    open(os.path.join(OUT, "m11b_ore.fkp"), "w").write("fkp 3 m11b_ore\ne i splitter 196,-70 N\ne c splitter 197,-72 S\n")
    keep = set().union(*(cells(l) for l, _ in others)) | {(195, -70), (196, -70), (197, -72)}
    district("m11b", box=(28, -214, 203, -8), stands=Stands("h17.json"), keep=keep, others=others, research="all", hands=("inserter", "long-handed-inserter", "fast-inserter", "bulk-inserter"), parts={"m11b_ports": ["ports"], "m11b": []})
