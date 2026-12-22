"""Drop a bench's checkpoints later than a tick, so the next AGAIN=1 goes on from before it: python lab/since.py BENCH TICK (BENCH "": the run's own)
A file changed while a play runs is taken for the one it pasted: stop first, change after; or drop what came since the paste."""
import glob, json, os, sys
D = "-" + sys.argv[1] if sys.argv[1] else ""
for f in glob.glob(f"C:/fk/.game/spine{D}/checkpoints/play-*.json"):
    if json.load(open(f))["tick"] > int(sys.argv[2]): os.remove(f)
r = sorted(json.load(open(f))["tick"] for f in glob.glob(f"C:/fk/.game/spine{D}/checkpoints/play-*.json"))
print("newest left", r[-3:], [round(t / 216000, 3) for t in r[-3:]])
