"""M11d: the floor works (m11d.fk), on h17.json; three splitters on standing belts."""
from base import *
if __name__ == "__main__":
    open(os.path.join(OUT, "m11d_ore.fkp"), "w").write("fkp 3 m11d_ore\ne a splitter 270,-34 S\ne b splitter 273,-51 W\ne c splitter 312,-75 W\n")
    district("m11d", box=(264, -76, 370, 30), stands=Stands("h17.json"), keep={(270, -34), (271, -34), (273, -51), (273, -50), (312, -75), (312, -74)}, research="all", hands=("inserter", "long-handed-inserter", "fast-inserter"), parts={"m11d": []})
    # its hand stops at 2,500 tiles: the far floor makers, on ore nobody else wants, go on to 6,000 (make_m10.py), and the near field's ore, eight a second of it, is left to home
    p = os.path.join(OUT, "m11d.fkp"); t = open(p).read(); a = "fast-inserter 345,-10\n"; assert a in t
    open(p, "w").write(t.replace(a, a[:-1] + " connect_to_logistic_network=true logistic_condition='" + '{"comparator":"<","constant":2500,"first_signal":{"name":"space-platform-foundation","type":"item"}}' + "'\n"))
