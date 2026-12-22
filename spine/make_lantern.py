"""The science platform. Its ground is the hub's starter foundation plus what the paste lays under itself."""
from base import *

HERE_E = os.path.join(HERE, "ents")
def ent(name, lines):
    with open(os.path.join(HERE_E, name + ".ent"), "w", newline="\n") as f:
        f.write("# written by make_lantern.py\n" + "\n".join(lines) + "\n")
ent("crush", ["crusher 0,-7 N recipe=$recipe", "in: inserter -1,-5 S", "inserter 0,-5 N"])
ent("bench", ["in: inserter -1,4 N", "inserter 0,4 S"])
ent("collector", ["asteroid-collector 0,0 E"])
ent("kiln", ["electric-furnace 0,6", "in: inserter -1,4 N", "inserter 0,4 S"])
panels = [(-6, -7), (5, -7), (-9, -7), (8, -7), (-6, 6), (-9, 6), (6, 6), (9, 6), (-2, 9), (2, 9)]
poles = ["post: medium-electric-pole -2,-5", "medium-electric-pole 1,-5", "medium-electric-pole -2,4", "medium-electric-pole 1,4",
         "medium-electric-pole 4,0", "medium-electric-pole -5,-1", "medium-electric-pole 5,4", "medium-electric-pole -5,4",
         "medium-electric-pole 4,-5", "medium-electric-pole -5,-5", "medium-electric-pole 0,8"]
ent("lantern", [f"solar-panel {x},{y}" for x, y in panels] + poles)

if __name__ == "__main__":
    d = elaborate(os.path.join(HERE, "lantern.fk"))
    say(d.findings)
    r = place_wires(d, standing_layout(d))
    say(r.findings) if hasattr(r, "findings") else None
    lay = r.layout if hasattr(r, "layout") else r
    ground = platform_ground([], box=(-20, -20, 20, 20), hub=(0, 0))
    say(check_ground(lay, ground, paste=True))
    say(check_power(lay)) if False else None
    write_layout(lay, os.path.join(OUT, "lantern.fkp"))
    print("lantern:", len(lay.entities), "entities", bill(lay) if "bill" in globals() else "")
