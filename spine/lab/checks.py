"""python lab/checks.py: what no single compile sees, over all that spine.plan pastes. Each check says what it found last; 0 or an empty list is clean."""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
for name, lines, *words in (("clash", 2), ("techs", 6), ("holes", 3), ("cut", 2), ("touch", 6), ("runon", 4), ("laps", 1), ("fed", 6), ("idle", 6), ("before", 6), *(("whole", 10, p) for p in ("nauvis", "vulcanus", "fulgora", "gleba", "aquilo")), ("hang", 8), ("reach", 2), ("hands", 6, "--bonus", "1"), ("drops", 4), ("stocked", 1), ("lifts", 6), ("early", 3), ("unmade", 4), ("covered", 3), ("whole_rocket", 3)):
    out = subprocess.run([sys.executable, os.path.join(here, name + ".py"), *words], capture_output=True, text=True).stdout.splitlines()
    print("-- " + " ".join([name, *words]), *(l[:200] for l in out[-lines:]), sep="\n   ")
