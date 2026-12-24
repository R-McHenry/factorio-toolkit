"""M11a: plastic from the far coal's upper half (m11a.fk), compiled on h17.json (the base with the launch yard standing)."""
from base import *
PORTS = [(300, -179), (252, -176), (205, -176)]
ent("m11a_ports", [f"p{i}: roboport {x},{y}" for i, (x, y) in enumerate(PORTS)])
if __name__ == "__main__":
    st = Stands("h17.json"); open(os.path.join(OUT, "m11a_water.fkp"), "w").write("fkp 3 m11a_water\ne p offshore-pump 351,-230 N\n")
    district("m11a", box=(180, -245, 412, -150), stands=st, research="all", tier="fast-transport-belt", hands=("inserter", "long-handed-inserter", "fast-inserter"), keep={(351, -230), (351, -231), (350, -230), (352, -230), (351, -229)}, joins=[(351, -228)], parts={"m11a_ports": ["ports"], "m11a_mine": ["c1", "c2"], "m11a_gp": ["gp", "c", "g", "p"], "m11a": []})
