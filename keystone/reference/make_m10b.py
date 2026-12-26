"""M10b: structures cast from ore on liquefaction's plastic (m10b.fk), on h15.json, beside M10a; two splitters on the ore belts."""
from base import *
if __name__ == "__main__":
    others = [(read_layout(os.path.join(OUT, n + ".fkp")), (0, 0)) for n in ("m10a", "m10a_fuel", "m10a_frame", "m10a_ports", "m10a_water", "m10a_coal")]
    open(os.path.join(OUT, "m10b_ore.fkp"), "w").write("fkp 3 m10b_ore\ne c splitter 213,-75 W\ne i splitter 272,-59 W\n")
    keep = set().union(*(cells(l) for l, _ in others)) | {(213, -74), (272, -59)}
    district("m10b", box=(186, -150, 346, -56), stands=Stands("h15.json"), keep=keep, others=others, research="all", hands=("inserter", "long-handed-inserter", "fast-inserter"), parts={"m10b": []})
    # the store's hand stops at 800: with the chest full to its 2,400 the casters rested for an hour, the plastic stood, the gas with it, and no light oil came for the fuel
    p = os.path.join(OUT, "m10b.fkp"); t = open(p).read(); a = "e sl/l/h fast-inserter 248,-105\n"; assert a in t
    open(p, "w").write(t.replace(a, a[:-1] + " connect_to_logistic_network=true logistic_condition='" + '{"comparator":"<","constant":800,"first_signal":{"name":"low-density-structure","type":"item"}}' + "'\n"))
