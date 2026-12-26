"""Fly a ship on a bench of its own and keep a line for every look: .game/BENCH/fly-RUN.jsonl.
  python3.12 keystone/lab/fly.py BENCH RUN DIR SHIP --tech path|spine [--know NAME[=LEVEL] ...] [--hold ITEM=N ...] [--stop STOP ...] [--hours H]
DIR/SHIP.fkp, SHIP_rail.fkp, SHIP_full.fkp and SHIP_floor.lua are the ship. Its hold is a stand-in: what --hold says and no more.
Nothing made here goes into the run. The last line says how it ended, and what it burnt."""
import argparse, json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from techs import closure, T
from fk.planner.game import running
a = argparse.ArgumentParser()
for w in ("bench", "run", "dir", "ship"): a.add_argument(w)
a.add_argument("--tech", default="path"); a.add_argument("--know", nargs="*", default=[]); a.add_argument("--hold", nargs="*", default=[])
a.add_argument("--stop", nargs="*", default=["fulgora:ice>110,carbon>200,thruster-fuel>10000", "aquilo:ice>110,thruster-fuel>15000", "solar-system-edge:quiet>60"])
a.add_argument("--hours", type=float, default=5); a.add_argument("--wire", default="-1.5,-4.5")
a = a.parse_args()
G = os.path.join(ROOT, ".game", a.bench); S = ["--sim", "--folder", G]
LUA = os.path.join(ROOT, "keystone", "lua")
def fk(*w, quiet=False):
    r = subprocess.run([sys.executable, "-m", "fk", *w], cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if not quiet: print(" ".join(w[:4])[:90], "->", out[-300:], flush=True)
    return out
lua = lambda f, *w, **k: fk("game", "--file", f if os.path.isabs(f) else os.path.join(LUA, f), *w, *S, **k)
go = lambda t: fk("sim", "run", t, "--folder", G, quiet=True)
if not os.path.exists(os.path.join(G, "planner")): fk("sim", "start", "--kickoff", "--folder", G)
elif not running(G): sys.exit(f"the game of bench {a.bench} is not running: name a new bench, or start it")
d = os.path.join(ROOT, a.dir)
SPINE = ["physical-projectile-damage-%d" % i for i in range(1, 7)] + ["weapon-shooting-speed-%d" % i for i in range(1, 7)] + ["stronger-explosives-%d" % i for i in range(1, 7)] + ["stronger-explosives-7=9"]
path = closure([n for n in T if n.endswith("solar-system-edge")])
know = path + (SPINE if a.tech == "spine" else []) + a.know
lua("bench_tech.lua", *know)
P = lua("bench_ship.lua", "name=" + a.ship).split()[-1]
lua(os.path.join(ROOT, "spine/lab/stock.lua"), "name=" + a.ship, "space-platform-foundation=2400")
lua(os.path.join(d, a.ship + "_floor.lua"), "surface=" + P)
go("6m")
for f in (a.ship, a.ship + "_rail"):
    if os.path.exists(os.path.join(d, f + ".fkp")): fk("paste", os.path.join(d, f + ".fkp"), "@0,0", "on", P, *S)
lua(os.path.join(ROOT, "spine/lab/mouths.lua"), P)
fk("game", f"local s=game.surfaces['{P}'] for _,g in pairs(s.find_entities_filtered{{type='entity-ghost'}}) do g.revive() end local n=#s.find_entities_filtered{{type='entity-ghost'}} "
   f"local w=s.find_entity('medium-electric-pole',{{{a.wire}}}).get_wire_connector(defines.wire_connector_id.circuit_red,true) "
   f"rcon.print('wired '..tostring(s.platform.hub.get_wire_connector(defines.wire_connector_id.circuit_red,true).connect_to(w))..' ghosts '..n)", *S)
lua(os.path.join(ROOT, "spine/lab/stock.lua"), "name=" + a.ship, *a.hold)
if os.path.exists(os.path.join(d, a.ship + "_full.fkp")): fk("paste", os.path.join(d, a.ship + "_full.fkp"), "@0,0", "on", P, *S)
go("10m")
lua(os.path.join(ROOT, "spine/lua/route.lua"), "name=" + a.ship, "nauvis:carbon>200", *a.stop)
log = open(os.path.join(G, f"fly-{a.run}.jsonl"), "w"); t0 = None; last = None; w0 = time.time()
while True:
    out = lua("voyage.lua", P, quiet=True)
    try: o = json.loads(out.splitlines()[-1])
    except Exception: print("?", out[-300:]); break
    if o.get("lost"): print("LOST", last and (last["way"], last["d"]), flush=True); log.write(json.dumps(o) + "\n"); break
    t0 = t0 or o["tick"]; last = o; o["h"] = (o["tick"] - t0) / 216000
    log.write(json.dumps(o) + "\n"); log.flush()
    if o.get("at") == "solar-system-edge": print("EDGE", flush=True); break
    if o["h"] > a.hours: print("TIME", flush=True); break
    go("30s" if (o.get("way") or "").endswith("edge") else "2m")
print(json.dumps({k: v for k, v in (last or {}).items() if k != "hold"}), "\nhold", (last or {}).get("hold"), f"\nwall {time.time()-w0:.0f} s", flush=True)
