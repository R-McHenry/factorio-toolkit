"""Writes t.plan: the test on the minute-60 save, parts given, studies at schedule.py's minutes (18 blue a minute,
logistics-2 early), home.plan's standing orders carried.   PYTHONPATH=. python3.12 keystone/opening/home2/tplan.py END [guard]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from schedule import schedule
order, done = schedule(18, True)
home = open(os.path.join(HERE, "..", "home.plan")).read().split("\n")
orders = [l.replace("--file smoke.lua", "--file ../smoke.lua") for l in home if l.startswith("on ") and not l.startswith("on smoke")]
waves = {61: ["advanced-material-processing"] if False else []}
waves = {}
for n in order:
    waves.setdefault(max(61, int(done[n] + 0.99)), []).append(n)
lines = ["# TEST (private game): mend.fkp and home2.fkp pasted on the minute-60 save, parts given, studies at schedule.py's minutes",
         "# (18 blue a minute, logistics-2 early); home.plan's standing orders carried over. Written by tplan.py.", "from h60",
         *orders, "on mon repeat 1m when time >= 61m do game --file t_mon.lua", "(", "  [", "    game --file t_place.lua clear",
         "    decon -44,66,-44,66", "    at +5s", "    paste mend.fkp @0,0 ghosts", "    paste home2.fkp @0,0 ghosts", "    at +2s",
         "    game --file t_place.lua build", "  ]"]
for m, names in sorted(waves.items()):
    lines += ["  [", f"    when time >= {m}m", f"    game --file t_study.lua {' '.join(names)}", "    at +1s",
              "    paste home2.fkp @0,0 ghosts", "    at +1s", "    game --file t_place.lua build", "  ]"]
if "guard" in sys.argv:
    lines += ["  [", "    when time >= 115m", "    paste guard.fkp @0,0 ghosts", "    at +2s", "    game --file t_place.lua build", "    game --file t_guard.lua", "  ]"]
    lines.insert(lines.index("(") , "on ammo repeat 1m when time >= 116m do game --file t_guard.lua")
lines += [")", "end +%sm" % sys.argv[1]]
open(os.path.join(HERE, "t.plan"), "w").write("\n".join(lines) + "\n")
print(sorted(waves.items()))
