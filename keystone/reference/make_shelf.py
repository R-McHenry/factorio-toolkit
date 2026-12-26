from base import *
ent("shelf_ports", ["a: roboport 22,90", "b: roboport 70,100", "c: roboport 98,110"])
district("shelf", box=(-60, 18, 108, 114), stands=Stands("f1.json"), research="electric-mining-drill", keep=reserved("shelf2", "mall") | rect(-36, 37, -28, 37) | rect(-28, 31, -28, 36), parts={
    "shelf_fe": ["fe", "fecoal", "~fc"], "shelf_cu": ["cu", "cucoal", "~cc"], "taps": ["fetap", "cutap"],
    "trunk_fe": ["~fe1", "~fe2"], "trunk_cu": ["~cu1", "~cu2"], "ports2": ["ports"], "coalpit": ["coal1", "coal2", "coalbox"]})
