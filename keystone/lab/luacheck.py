"""Every Lua file the plan names, read by the game's own `load`: a slip in one (a goods list written two signs too early) passes `--check` and is told only by an empty landing pad, fifty hours in.   luacheck.py PLAN BENCH      a game must stand in .game/BENCH"""
import os, re, subprocess, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); root = os.path.dirname(here); plan, bench = sys.argv[1:3]
files = sorted({f for l in open(os.path.join(here, plan)) for f in re.findall(r"--file (\S+\.lua)", l)}); bad = 0; missing = []
def path(f):
    for d in (here, os.path.join(root, "fk", "library"), os.path.join(root, "fk")):
        if os.path.exists(os.path.join(d, f)): return os.path.join(d, f)
code = []
for f in files:
    p = path(f)
    if not p: missing.append(f); continue
    t = open(p).read(); assert "]===]" not in t; code.append((f, t))
for f, t in code:
    tmp = os.path.join(root, ".game", bench, "luacheck.lua"); open(tmp, "w").write(f"local ok, why = load([===[\nlocal ARGS = {{}}\n{t}]===]) rcon.print(ok and 'reads' or why)")
    r = subprocess.run([sys.executable, "-m", "fk", "game", "--sim", "--folder", os.path.join(root, ".game", bench), "--file", tmp], capture_output=True, text=True, cwd=root); s = (r.stdout + r.stderr).strip()
    if s != "reads": bad += 1; print(f, s[:300])
print(len(code), "files,", bad, "bad,", "not found:", missing)
