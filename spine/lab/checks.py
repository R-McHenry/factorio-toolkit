"""python lab/checks.py: what no single compile sees, over all that spine.plan pastes. Each check says what it found last; 0 or an empty list is clean."""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
for name, lines in (("clash", 2), ("cut", 2), ("fed", 6), ("idle", 6), ("whole", 6), ("reach", 2)):
    out = subprocess.run([sys.executable, os.path.join(here, name + ".py"), *(["nauvis"] if name == "whole" else [])], capture_output=True, text=True).stdout.splitlines()
    print(f"-- {name}", *(l[:200] for l in out[-lines:]), sep="\n   ")
