"""The tables of backstop_big.sh run, from the rows it has set up. `run lanes` also prints the sensors' side tiles."""
import os, subprocess, sys
STEPS = sys.argv[1:] or ["steady", "jump", "shut"]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def run(t): sh("python3.12", "-m", "fk", "sim", "run", t, "--folder", ".game/bstop")
def draw(p): sh("keystone/bench/backstop_big.sh", "draw", str(p))
def stat():
    out = {}
    for l in sh("keystone/bench/backstop_big.sh", "stat").splitlines():
        if " t=" in l: out[l.split()[0]] = {k: int(v) for k, v in (x.split("=") for x in l.split()[1:])}
    return out
def say(*a): print(*a, flush=True)
def rates(a, b, n):
    dt = (b[n]["t"] - a[n]["t"]) / 60
    return {k[4:]: (v - a[n].get(k, 0)) / dt for k, v in b[n].items() if k.startswith("got:")}
PAIRS = (("RedPlain", "RedBack"), ("SciPlain", "SciBack"))
def compare(a, b, what):
    for p, q in PAIRS:
        x, y = rates(a, b, p), rates(a, b, q)
        say(f"  {what:5} {q:8}", "  ".join(f"{k.split('-')[0]} {x[k]:.3f}->{y.get(k, 0):.3f}/s loss {100 * (1 - y.get(k, 0) / x[k]):.1f}%" for k in sorted(x)))
def held(s, n): return f"{n:8} plates {s[n]['plates']:6} plastic {s[n]['plastic']:5} " + " ".join(f"{k[4:]}={v}" for k, v in sorted(s[n].items()) if k.startswith('lie:'))
if "steady" in STEPS:
  say("steady: delivered plain->backstop, 20 min after 10 to settle")
  for p in (100, 85, 70, 50):
    draw(p); run("10m"); a = stat(); run("20m"); b = stat()
    compare(a, b, f"{p}%")
    for n in b: say("      ", held(b, n))
if "jump" in STEPS:
  say("jumping: 30 % and 100 % of the block's full rate, 3 min each, 4 times; then the same with a taker of all the belt gives")
  for high, what in ((99.99, "jump"), (100, "gulp")):
    draw(30); run("10m"); a = stat()
    for i in range(8):
        draw(high if i % 2 == 0 else 30); run("3m")
    compare(a, stat(), what)
if "shut" not in STEPS: sys.exit()
draw(100); run("10m")
draw(0); run("25m"); s = stat()
say("outlet shut 25 min: what lies in the block and its outlet belts")
for n in s: say("  ", held(s, n))
run("35m")
say("opened after an hour shut: delivered/s by the minute")
draw(100); a = stat()
for i in range(30):
    run("1m"); b = stat()
    say(f"  min {i + 1:2}", " | ".join(f"{n} " + " ".join(f"{v:.2f}" for _, v in sorted(rates(a, b, n).items())) for n in ("RedPlain", "RedBack", "SciPlain", "SciBack")))
    a = b
