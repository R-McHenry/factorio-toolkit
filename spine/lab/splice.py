"""A planet's block from a line of it on, played from a checkpoint's save: what a bench knows already need not be played again.

    python lab/splice.py PLANET SAVE "FIRST LINE STARTS SO" [EXTRA LINE ...]  -> lab/.PLANET_on.plan     (SAVE: play-xxxx, a name in planner/write/saves; "" goes on from now)
"""
import sys, os
planet, save, first, *more = sys.argv[1:]
here = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(here, f".{planet}.plan"), encoding="utf8").read()
i = s.index(first); i = s.rindex("\n", 0, i) + 1
j = s.index("]\non ", i)
out = (f"from {save}\n" if save else "") + "[\n" + "".join(f"      {m}\n" for m in more) + s[i:j] + "]\nend +60h\n"
open(os.path.join(here, f".{planet}_on.plan"), "w", encoding="utf8", newline="\n").write(out)
