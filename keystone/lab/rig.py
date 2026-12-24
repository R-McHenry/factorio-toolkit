"""Fly the bare test rig over the last leg and keep what it used: rig.py BENCH RUN "KNOW ..." KEY=VALUE ...   (rig.lua's words). Log: .game/BENCH/RUN.jsonl"""
import json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
from techs import closure, T
from fk.planner.game import running
bench, run, know, kv = sys.argv[1], sys.argv[2], sys.argv[3].split(), sys.argv[4:]
G = os.path.join(ROOT, ".game", bench)
def fk(*w):
    r = subprocess.run([sys.executable, "-m", "fk", *w], cwd=ROOT, capture_output=True, text=True); return (r.stdout + r.stderr).strip()
lua = lambda f, *w: fk("game", "--file", os.path.join(ROOT, "keystone", "lua", f), *w, "--sim", "--folder", G)
if not os.path.exists(os.path.join(G, "planner")): fk("sim", "start", "--kickoff", "--folder", G)
elif not running(G): fk("sim", "start", "--folder", G)
print(lua("bench_tech.lua", *closure([n for n in T if n.endswith("solar-system-edge")]), *know)); print(lua("rig.lua", *kv)[:600], flush=True)
import fcntl; lock = open(os.path.join(G, "rig.lock"), "w"); fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)      # one rig a bench
log = open(os.path.join(G, run + ".jsonl"), "w"); t0 = None; last = {}
for i in range(400):
    o = json.loads(lua("rig_state.lua", "x").splitlines()[-1]); t0 = t0 or o["tick"]; o["min"] = (o["tick"] - t0) / 3600; log.write(json.dumps(o) + "\n"); log.flush()
    if o.get("lost"): print("LOST after", last.get("min"), "min at", last.get("d")); break
    if o.get("at") == "solar-system-edge": print("EDGE in", o["min"], "min"); last = o; break
    last = o; fk("sim", "run", "2m", "--folder", G)
print(json.dumps({k: last.get(k) for k in ("min", "d", "v", "used", "kills", "n", "pieces", "tiles", "low", "near")}))
