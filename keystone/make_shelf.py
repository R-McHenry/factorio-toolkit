from base import *
ent("shelf_ports", ["a: roboport 22,90", "b: roboport 70,100", "c: roboport 98,110"])
ent("shelf_fe", ["inserter -35,77 W"] + line((-34, 77), (-34, 85), (-2, 85)))
END = lambda x, y, plate: [f"splitter {x},{y} E filter='{{\"name\":\"{plate}\",\"quality\":\"normal\",\"comparator\":\"=\"}}' output_priority=right", f"transport-belt {x + 1},{y - 1} E"]   # plates go on, coal stops in the stub
ent("trunk_fe", END(-1, 85, "iron-plate") + line((0, 85), (1, 85), (1, 96), (100, 96), (100, 97)))
ent("trunk_cu", END(-35, 21, "copper-plate") + line((-34, 21), (-32, 21), (-32, 48), (27, 48), (27, 94), (106, 94), (106, 95)))
ent("shelf_cu", ["inserter -37,30 E"] + line((-38, 30), (-38, 22), (-57, 22), (-57, 21), (-36, 21)))
district("shelf", box=(-60, 18, 108, 114), stands=Stands("f1.json"), research="electric-mining-drill", keep=reserved("shelf2_fe", "shelf2_cu", "mall"), parts={
    "shelf_fe": [f"fe{i}" for i in range(1, 11)] + ["febelt", "fecoal"], "shelf_cu": ["cu1", "cu2", "cu3", "cu4", "cu5", "cubelt", "cucoal"], "trunk_fe": ["trunkfe"], "taps": ["tfe1", "tfe2", "tfe3", "tcu1"], "trunk_cu": ["trunkcu"], "ports2": ["ports"], "coalpit": ["coal1", "coal2", "coalbox"]})
