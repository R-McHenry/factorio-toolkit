"""Would the game join pipes or undergrounds of two of our drawings that were compiled apart? Every stage's files against M1's reading and each other. python3.12 keystone/lab/pairs.py"""
import sys, os, glob, itertools
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from base import *
AT = {"swarm_works": (110, -52)}
names = ["l1_iron", "l1_labs", "r1", "swarm_works", "m2", "m0", "m0_hop", "m3_long", "m3_smelt", "m3_mine", "m4", "m4_water", "m4_wells", "m4_coal", "m4_silo"]
L = {n: (read_layout(os.path.join(OUT, n + ".fkp")), AT.get(n, (0, 0))) for n in names if os.path.exists(os.path.join(OUT, n + ".fkp"))}
L["m1 as read"] = (Stands("m1.json").readings[0].layout, (0, 0)); found = 0
for a, b in itertools.combinations(L, 2):
    (la, da), (lb, db) = L[a], L[b]; u = crossed(la, [(lb, db)], at=da) if la is not lb else []
    if db == (0, 0): p = strangers(la, [lb], at=da)
    elif da == (0, 0): p = strangers(lb, [la], at=db)
    if u or p: found += 1; print(a, "x", b, "| undergrounds", u[:6], "| pipes that meet", p[:6])
print(len(L), "drawings,", found, "pairs that touch")
