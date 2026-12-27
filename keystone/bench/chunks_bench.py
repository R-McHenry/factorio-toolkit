"""How many chunks a platform catches. In the root, with a sim game in .game/chunks:
    python3.12 keystone/bench/chunks_bench.py BATCH [...]      batches are listed in chunks_batches.py
Each batch builds its platforms afresh, warms up, then counts; rows go to SCRATCH/chunks/BATCH.json."""
import json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
G = os.path.join(ROOT, ".game", "chunks")
OUT = os.environ.get("CHUNKS_OUT", "/tmp/claude-0/s/777101255668/scratchpad/chunks")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def fk(*w):
    r = subprocess.run([sys.executable, "-m", "fk", *w], cwd=ROOT, capture_output=True, text=True,
                       env=dict(os.environ, FK_HINDSIGHT="off"))
    if r.returncode:
        raise SystemExit("fk %s: %s" % (w[:3], r.stdout + r.stderr))
    return r.stdout.strip()

def lua(file, *words):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(ROOT, "keystone", "bench", file), *words)

def run(name, plats, warm, step, steps):
    print(lua("chunks_setup.lua", "x"))
    fk("sim", "run", "1s", "--folder", G)
    for i, c in enumerate(plats):
        kv = ["%s=%s" % (k, v) for k, v in c.items() if k not in ("sweep", "hold")]
        print(lua("chunks_build.lua", "name=p%02d" % i, *kv), flush=True)
    words = ["p%02d:%s:%d" % (i, c["d"] - c.get("hold", 0) if "d" in c and not c.get("loop") else "-", c.get("sweep", 0)) for i, c in enumerate(plats)]
    for _ in range(max(1, warm // step)):
        fk("sim", "run", "%ds" % step, "--folder", G)
        first = json.loads(lua("chunks_count.lua", *words).splitlines()[-1])
    rows = [dict(cfg=c, samples=[]) for c in plats]
    kills0 = {k: v["kills"] for k, v in first.items()}
    t0 = time.time()
    for n in range(steps):
        fk("sim", "run", "%ds" % step, "--folder", G)
        o = json.loads(lua("chunks_count.lua", *words).splitlines()[-1])
        for i, row in enumerate(rows):
            row["samples"].append(o["p%02d" % i])
        json.dump(dict(step=step, rows=rows, kills0=kills0), open(os.path.join(OUT, name + ".json"), "w"))
    print(name, "done in %.0f s" % (time.time() - t0))

if __name__ == "__main__":
    from chunks_batches import B
    import fcntl
    lock = open(os.path.join(OUT, "lock"), "w"); fcntl.flock(lock, fcntl.LOCK_EX)    # one batch at a time: each clears the game
    for name in sys.argv[1:]:
        run(name, *B[name])
