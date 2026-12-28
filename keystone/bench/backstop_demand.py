"""The tables of backstop_demand.sh run, from the rows it has set up."""
import os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def run(t): sh("python3.12", "-m", "fk", "sim", "run", t, "--folder", ".game/bstop")
def draw(n, *names): sh("keystone/bench/backstop_bench.sh", "draw", str(n), *names)
def stat(): return {l.split()[0]: {k: int(v) for k, v in (x.split("=") for x in l.split()[1:])} for l in sh("keystone/bench/backstop_demand.sh", "stat").splitlines() if "=" in l}
def rate(a, b, n): return (b[n]["got"] - a[n]["got"]) * 60 / (b[n]["t"] - a[n]["t"])
DRAW = dict(C30=3, C50=5, C60=6, C70=7, C80=8, C90=9, Cfull=10, Plain=7, L70=7, L90=9, H70=7, H90=9)
sh("keystone/bench/backstop_demand.sh", "draws"); run("10m"); a = stat(); run("20m"); b = stat()
print("steady, 20 min: row, delivered/s, loss, held at the end")
for n, d in DRAW.items(): print(f"  {n:6} {rate(a, b, n):6.2f} of {3 * d:2} {100 * (1 - rate(a, b, n) / (3 * d)):5.1f}%  held {b[n]['held']}")
print("jumps on Cjump, 3 min each: draw/s, delivered/s")
a = stat()
for i in range(8):
    d = 10 if i % 2 == 0 else 3
    draw(d, "Cjump"); run("3m"); b = stat(); print(f"  {3 * d:2} {rate(a, b, 'Cjump'):6.2f}"); a = b
rows = [n for n in DRAW if n.startswith("C")] + ["Plain"]
draw(0, *rows); run("5m"); a = stat(); run("2m"); b = stat()
print("outlet shut: held at rest, taken in over the last 2 min (ore equivalents, 18 tiles of outlet belt included)")
for n in rows: print(f"  {n:6} {b[n]['held']:5} {b[n]['held'] - a[n]['held']}")
print("a row emptied behind the counter's back, then drawn in full: delivered/s by the minute")
draw(10, "C50"); run("3m")
sh("python3.12", "-m", "fk", "game", "--file", "keystone/bench/backstop_wipe.lua", "C50", "--sim", "--folder", ".game/bstop")
a = stat()
for i in range(4):
    run("1m"); b = stat(); print(f"  {rate(a, b, 'C50'):6.2f}  held {b['C50']['held']}"); a = b
