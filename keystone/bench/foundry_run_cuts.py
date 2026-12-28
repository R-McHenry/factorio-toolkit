import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from foundry_bench import *
def rig(*a): lua("rig", *a)
def W(label, m, keys="AB", full=True): window(label, m, keys, full)
# ore cut
rig(w("cut","A",1,"iron-ore")); W("ore cut 0-5", 5, "A"); W("ore cut 5-10", 5, "A")
rig(w("give","A",1,"iron-ore")); W("ore back 0-2", 2, "A"); W("ore back 2-7", 5, "A")
# calcite cut, both metals, two hours
rig(w("cut","A",0), w("cut","B",0)); W("calcite cut 0-5", 5); W("calcite cut 5-30", 25); W("calcite cut 30-120", 90)
rig(w("give","A",0,"calcite"), w("give","B",0,"calcite")); W("calcite back 0-2", 2); W("calcite back 2-7", 5)
# steel outlet shut
rig(w("shut","A",33)); W("steel shut 0-5", 5, "A"); W("steel shut 5-25", 20, "A")
rig(w("open","A",33)); W("steel open 0-2", 2, "A"); W("steel open 2-7", 5, "A")
rig(w("shut","A",17)); W("plates shut 0-5", 5, "A"); W("plates shut 5-25", 20, "A")
rig(w("open","A",17)); W("plates open 0-2", 2, "A"); W("plates open 2-7", 5, "A")
rig(w("shut","A",17), w("shut","A",33), w("shut","B",17), w("shut","B",33)); W("all shut 0-5", 5); W("all shut 5-30", 25)
rig(w("open","A",17), w("open","A",33), w("open","B",17), w("open","B",33)); W("all open 0-2", 2); W("all open 2-7", 5)
# power, all three
pw = lambda kind: [f"{kind}@{BLOCKS[k][0] - 7},{BLOCKS[k][1] + 4}" for k in BLOCKS]
rig(*pw("dark")); W("dark 0-5", 5, "ABC"); W("dark 5-40", 35, "ABC")
rig(*pw("light")); W("light 0-2", 2, "ABC"); W("light 2-7", 5, "ABC"); W("light 7-17", 10, "ABC")
