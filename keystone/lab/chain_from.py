"""A chain from a save of an older plan: run_STAGE.plan with what the stages before it would have standing, for a rehearsal of the rest.   chain_from.py gleba   (raid3: Fulgora stands, the front depots were put there by hand)"""
import os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import make_run
from make_front import HOLD_IT, GROUND
first = sys.argv[1]; begin, L, O = make_run.run(first, make_run.STAGES[-1])
whole = make_run.run("opening", make_run.STAGES[-1])[2]
beats = [re.sub(r" and built sv_\w+", "", o).replace("done m7_sent", "time > 1m") for o in whole if o.startswith(("on m7_tails", "on m7_clean", "on r1_tour"))]
front = ["[ # the front depots and the strikes, which this save's plan did not know yet", "  game --file lua/benchstore.lua 209,10 buffer-chest=15 roboport=12 big-mining-drill=14", "  at +1m", "  front_f: paste out/front.fkp @0,0 ghosts force", "  when built front_f"] + HOLD_IT[1:-1] + ["  paste out/arms_more.fkp @0,0 ghosts", "  paste out/stone_pit.fkp @0,0 ghosts"] + [l for l in GROUND[1:] if "save" not in l] + ["]"]
while front[-2].strip().startswith("at "): del front[-2]
L = [l.replace("made buffer-chest >= 19", "made buffer-chest >= 6") for l in L]
f = os.path.join(HERE, f"run_{first}.plan")
open(f, "w").write("\n".join([f"# The run from {first} on (written by lab/chain_from.py)", f"from {begin}"] + front + make_run.slots(L) + beats + O + ["end +4800m", ""])); print(f, len(L), "lines", len(beats + O), "standing orders")
