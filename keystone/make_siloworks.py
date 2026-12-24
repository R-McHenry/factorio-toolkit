"""The silo's own maker (siloworks.fk) and the taps that put brick, steel and processing units into the robots' stock. 1,000 concrete, 1,000 steel, 200 processing units, 200 electric engines, 100 pipes: one silo."""
from base import *
C = "iron-chest"
ent("siloworks", [f"p1: {C} 59,33", "fast-inserter 60,33 W", "k1: assembling-machine-2 62,33 recipe=concrete", "fast-inserter 64,33 W",
    f"p3: {C} 69,29", "fast-inserter 68,29 E", "k2: assembling-machine-2 66,29 recipe=concrete", "fast-inserter 66,31 N",
    "s: assembling-machine-2 66,33 recipe=rocket-silo", f"q1: {C} 69,32", "fast-inserter 68,32 E", f"q2: {C} 69,33", "fast-inserter 68,33 E", f"q3: {C} 69,34", "fast-inserter 68,34 E",
    "inserter 66,35 N", "o: passive-provider-chest 66,36"]
    + [f"pipe 65,{y}" for y in range(23, 27)] + [f"pipe {x},26" for x in (62, 63, 64, 66)] + ["pipe 66,27"] + [f"pipe 62,{y}" for y in range(27, 32)])
def tap(k, hand, d, chest, item, most): return [f"{k}: inserter {hand} {d}", f"passive-provider-chest {chest}"], (k, item, most)
taps = [tap("brick", "99,85", "E", "98,85", "stone-brick", 520), tap("steel", "114,94", "W", "115,94", "steel-plate", 1050)]
ent("silotaps", [l for t, _ in taps for l in t])
open(os.path.join(HERE, "silotaps.fk"), "w").write("# written by make_siloworks.py: brick and steel into the robots' stock, up to what one silo takes\nbox (-60, -100) (320, 260)\nt = Literal<file=\"ents/silotaps.ent\"> @(0, 0)\n" + "".join(
    f"set t/{k}: connect_to_logistic_network = true\nset t/{k}: logistic_condition = {{first_signal: {{type: item, name: {i}}}, comparator: \"<\", constant: {n}}}\n" for _, (k, i, n) in taps))
if __name__ == "__main__":
    K = ["logistics", "fluid-handling", "automation-2", "fast-inserter", "concrete", "rocket-silo", "advanced-material-processing", "logistic-robotics"]
    r1 = [(read_layout(os.path.join(OUT, "r1.fkp")), (0, 0))]
    district("siloworks", box=(56, 23, 74, 40), stands=Stands("m1.json"), others=r1, research="all", parts={"siloworks": []})
    district("silotaps", box=(90, 80, 120, 100), stands=Stands("m1.json"), research="all", parts={"silotaps": []})
    print("pipes that meet R1's:", strangers(read_layout(os.path.join(OUT, "siloworks.fkp")), [r1[0][0]]))
    # the tap on M4's processing units: its place is lit by M4's own poles, beside the belt that ends at the silo
    open(os.path.join(OUT, "m4_tap.fkp"), "w").write('fkp 3 m4_tap\ne h inserter 247,132 N connect_to_logistic_network=true logistic_condition=\'{"comparator":"<","constant":230,"first_signal":{"name":"processing-unit","type":"item"}}\'\ne c passive-provider-chest 247,133\n')
