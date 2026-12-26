"""Fly one of keystone/ship's drawings: voyage.py BENCH RUN SHIP "KNOW ..." from=PLANET to=STOPS mw=N fuel=P SETTLE=MIN ITEM=N ...   Log .game/rig-BENCH/RUN.jsonl (rigtable.py reads it)."""
import fcntl, json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
from techs import closure, T
from fk.planner.game import running
bench, run, ship, know = sys.argv[1:5]; kv = dict(a.split("=", 1) for a in sys.argv[5:]); G = os.path.join(ROOT, ".game", "rig-" + bench); settle = kv.pop("SETTLE", "3"); step = kv.pop("STEP", "20s"); at = kv.pop("AT", None); stop = float(kv.pop("STOP", "9")); track = int(kv.pop("TRACK", "0"))      # AT=A,B,0.6: the flight begins there on leg A to B; TRACK=N: N looks at every big one, 0.2 s apart, instead of the log
def fk(*w):
    r = subprocess.run([sys.executable, "-m", "fk", *w], cwd=ROOT, capture_output=True, text=True); return (r.stdout + r.stderr).strip()
lua = lambda f, *w: fk("game", "--file", f if "/" in f else os.path.join(ROOT, "keystone", "lua", f), *w, "--sim", "--folder", G)
if not os.path.exists(os.path.join(G, "planner")): fk("sim", "start", "--kickoff", "--folder", G)
elif not running(G): fk("sim", "start", "--folder", G)
lock = open(os.path.join(G, "rig.lock"), "w"); fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
D = os.path.join(ROOT, "keystone", "ship", "out"); say = lambda *a: print(*a, flush=True)
say(lua("bench_tech.lua", *closure([n for n in T if n.endswith("solar-system-edge")]), *know.split()))
P = lua("ship_bench.lua", "make", "name=" + ship, "from=" + kv.pop("from", "aquilo")).split()[-1]; say(lua(f"{D}/{ship}_floor.lua", "surface=" + P))
say(fk("paste", f"{D}/{ship}.fkp", "@0,0", "on", P, "--sim", "--folder", G)[-300:])
stops = kv.pop("to", "solar-system-edge")
if kv.pop("ENGINE", None):      # a ship with its own power and fluids: the hub's wire to the post beside it, and its speed as signal S, as spine/lua/meter.lua and route.lua set them in the run
    say(fk("game", "--file", os.path.join(ROOT, "spine", "lua", "meter.lua"), "surface=" + P, "--sim", "--folder", G)); say(fk("game", "for _, p in pairs(game.forces.player.platforms) do local c = p.hub.get_or_create_control_behavior() c.read_contents = true c.read_speed, c.speed_signal = true, {type = 'virtual', name = 'signal-S'} rcon.print('hub reads') end", "--sim", "--folder", G))
say(lua("ship_bench.lua", "finish", *[f"{k}={v}" for k, v in kv.items()])); fk("sim", "run", settle + "m", "--folder", G)
say("after settling:", lua("rig_state.lua", "x")[:900]); say(lua("ship_bench.lua", "finish", "to=" + stops, "wait=" + kv.get("wait", "120")))
if at: fk("sim", "run", "20s", "--folder", G); a, b, d = at.split(","); say(lua("jump.lua", f"from={a}", f"to={b}", f"at={d}"))
if track:
    fk("sim", "run", "60s", "--folder", G)
    with open(os.path.join(G, run + ".track"), "w") as f:
        for i in range(track): f.write(lua("track.lua", "x").splitlines()[-1] + "\n"); fk("sim", "run", "0.2s", "--folder", G)
    sys.exit()
log = open(os.path.join(G, run + ".jsonl"), "w"); t0 = None; last = {}
for i in range(4000):
    o = json.loads(lua("rig_state.lua", "x").splitlines()[-1]); t0 = t0 or o["tick"]; o["min"] = (o["tick"] - t0) / 3600; log.write(json.dumps(o) + "\n"); log.flush()
    if o.get("lost"): say("LOST after", last.get("min"), "min at", last.get("way"), last.get("d")); break
    if isinstance(o.get("n"), dict) and not o["n"].get("thruster"): say("LOST, adrift after", o["min"]); log.write('{"lost":true}\n'); break
    if (o.get("d") or 0) >= stop: last = o; say("stopped at", o["d"]); break
    if o.get("at") == "solar-system-edge": say("EDGE in", o["min"], "min"); last = o; break
    last = o; fk("sim", "run", step, "--folder", G)
say(json.dumps({k: last.get(k) for k in ("min", "d", "v", "used", "kills", "n", "pieces", "tiles", "low", "near")}))
