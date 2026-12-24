"""M10a: liquefaction and rocket fuel by the far coal (m10a.fk), compiled on h15.json (the base's north side at hour 14.5); the splitter on the coal's trunk and the water's way from the northern lake by hand."""
from base import *
from make_m4w import pipe_run
PORTS = [(296, -160), (252, -134), (206, -132), (244, -96), (344, -178), (362, -206)]
ent("m10a_ports", [f"p{i}: roboport {x},{y}" for i, (x, y) in enumerate(PORTS)])
WAY = [(367, -222), (356, -222), (356, -124), (353, -124)]
if __name__ == "__main__":
    st = Stands("h15.json"); hand = ["offshore-pump 367,-223 N"] + pipe_run(*WAY)
    lay = [tuple(map(int, next(w for w in l.split()[1:] if "," in w).split(","))) for l in hand]; print("water's way on something:", sorted(set(lay) & (st.cells | HARD)))
    open(os.path.join(OUT, "m10a_water.fkp"), "w").write("fkp 3 m10a_water\n" + "".join(f"e w{i} {l}\n" for i, l in enumerate(hand)))
    open(os.path.join(OUT, "m10a_coal.fkp"), "w").write("fkp 3 m10a_coal\ne s splitter 346,-111 S\n")
    print("over the trunk:", {(346, -111), (347, -111)} & st.cells)
    district("m10a", box=(186, -210, 366, -78), stands=st, research="all", hands=("inserter", "long-handed-inserter", "fast-inserter"), keep=set(lay) | {(346, -111)} | rect(203, -110, 251, -78) | rect(193, -88, 200, -78), joins=[(353, -124)], parts={"m10a_ports": ["ports"], "m10a_fuel": ["rf1", "rf2", "st", "c", "d"], "m10a": []})
