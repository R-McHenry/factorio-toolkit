"""How fast a planner's game runs, and what a look costs it: python lab/pace.py [BENCH] (none: the run itself)"""
import os, subprocess, sys, time
folder = r"C:\fk\.game\spine" + (f"-{sys.argv[1]}" if sys.argv[1:] else "")
def tick():
    a = time.time()
    o = subprocess.run([sys.executable, "-m", "fk", "game", "rcon.print(game.tick)", "--sim", "--folder", folder], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "C:/fk"}).stdout.split()
    return time.time(), int(o[0]), time.time() - a
a = tick(); time.sleep(10); b = tick()
print(f"{(b[1] - a[1]) / (b[0] - a[0]):.0f} ticks a second ({(b[1] - a[1]) / (b[0] - a[0]) / 60:.1f} times real); a word took {a[2]:.2f} s")
