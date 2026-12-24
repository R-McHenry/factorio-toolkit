"""The silo's own maker (siloworks.fk) and the taps that put brick, steel and processing units into the robots' stock. 1,000 concrete, 1,000 steel, 200 processing units, 200 electric engines, 100 pipes: one silo."""
from base import *
C = "steel-chest"
Y = 4      # everything but the water's way in lies this far south of where it was first drawn: L1's iron runs along row 27
ent("siloworks", [f"p1: {C} 59,{33 + Y}", f"fast-inserter 60,{33 + Y} W", f"k1: assembling-machine-2 62,{33 + Y} recipe=concrete", f"fast-inserter 64,{33 + Y} W",
    f"p3: {C} 69,{29 + Y}", f"fast-inserter 68,{29 + Y} E", f"k2: assembling-machine-2 66,{29 + Y} recipe=concrete", f"fast-inserter 66,{31 + Y} N",
    f"s: assembling-machine-2 66,{33 + Y} recipe=rocket-silo"] + [l for k in range(3) for l in (f"q{k + 1}: {C} 69,{32 + k + Y}", f"fast-inserter 68,{32 + k + Y} E")] + [f"inserter 66,{35 + Y} N", f"o: passive-provider-chest 66,{36 + Y}"]
    + ["pipe-to-ground 65,23 N", "pipe-to-ground 65,29 S"] + [f"pipe {x},30" for x in range(62, 67)] + ["pipe 66,31"] + [f"pipe 62,{y}" for y in range(31, 36)])
def tap(k, hand, d, chest, item, most): return [f"{k}: inserter {hand} {d}", f"passive-provider-chest {chest}"], (k, item, most)
taps = [tap("brick", "99,85", "E", "98,85", "stone-brick", 520), tap("steel", "114,8", "E", "113,8", "steel-plate", 1050)]
ent("silotaps", [l for t, _ in taps for l in t])
open(os.path.join(HERE, "silotaps.fk"), "w").write("# written by make_siloworks.py: brick and steel into the robots' stock, up to what one silo takes\nbox (-60, -100) (320, 260)\nt = Literal<file=\"ents/silotaps.ent\"> @(0, 0)\n" + "".join(
    f"set t/{k}: connect_to_logistic_network = true\nset t/{k}: logistic_condition = {{first_signal: {{type: item, name: {i}}}, comparator: \"<\", constant: {n}}}\n" for _, (k, i, n) in taps))
if __name__ == "__main__":
    K = ["logistics", "fluid-handling", "automation-2", "fast-inserter", "concrete", "rocket-silo", "advanced-material-processing", "logistic-robotics"]
    r1 = [(read_layout(os.path.join(OUT, "r1.fkp")), (0, 0))]
    district("siloworks", box=(50, 20, 80, 46), stands=Stands("m1.json"), others=r1, research="all", parts={"siloworks": []})
    district("silotaps", box=(90, 80, 120, 100), stands=Stands("m1.json"), research="all", parts={"silotaps": []})
    print("pipes that meet R1's:", strangers(read_layout(os.path.join(OUT, "siloworks.fkp")), [r1[0][0]]))
    # what the silo's maker and the yard take from belts: processing units and structures beside M4's belts to the silo, green circuits and gears off R1's works, which rests, batteries off M4's robot works; each up to a stock
    T = [("247,132", "N", "247,133", "processing-unit", 230), ("277,170", "S", "277,169", "low-density-structure", 400), ("144,-48", "S", "144,-49", "electronic-circuit", 500), ("126,-43", "W", "127,-43", "iron-gear-wheel", 1500), ("208,192", "W", "209,192", "battery", 620)]
    open(os.path.join(OUT, "m4_tap.fkp"), "w").write("fkp 3 m4_tap\n" + "".join(f"e h{i} inserter {h} {d} connect_to_logistic_network=true logistic_condition='{{\"comparator\":\"<\",\"constant\":{n},\"first_signal\":{{\"name\":\"{item}\",\"type\":\"item\"}}}}'\ne c{i} passive-provider-chest {c}\n" for i, (h, d, c, item, n) in enumerate(T)))
