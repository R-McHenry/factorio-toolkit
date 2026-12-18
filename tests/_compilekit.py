"""Helpers for the compile-level tests: a tiny design and scripts, written into temp folders."""
import os

SRC = '''
import Chest from "machines.fk"
module Src<item> box (0, 0) (0, 0) {
  c = Chest @(0, 0)
  port take: out $item @cells (0, 0)
}
module Dst<item> box (0, 0) (0, 0) {
  c = Chest @(0, 0)
  port fill: in $item @cells (0, 0)
}
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
'''

#: a script: every step by hand, judged
FULL = '''
import os
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
j = judge(d, r.layout, t, routed=r)
write_layout(r.layout, os.path.join(out_dir(OUTD), "lay.fkp"))
'''

#: a script that never calls the judge
NOJUDGE = '''
from fk.api import *
force(research="none")
d = elaborate(SRC)
t = asks(d)
r = route(d, standing_layout(d), t)
'''


def write(folder, name, text):
    p = os.path.join(folder, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def script(folder, body, src=SRC, name="s.fk"):
    """Write the design and a script over it; return the script path."""
    sp = write(folder, name, src)
    head = f"SRC = {sp!r}\nOUTD = {os.path.join(folder, 'o')!r}\n"
    return write(folder, "make_s.py", head + body)


#: a second pair of ends and a second net, so a compile has two nets
SRC2 = SRC + '''
c = Src<item=iron-plate> @(0, 4)
e = Dst<item=iron-plate> @(8, 4)
net m: c.take rate=0.5/s -> e.fill rate=0.5/s
'''


def run(folder, body, out="out", src=SRC, name="s.fk", **kw):
    """Write the design and the script, run it as ``fk compile`` does; (CompileResult, echoed lines)."""
    from fk.compile import context
    lines = []
    sp = script(folder, body, src=src, name=name)
    res = context.run_script(sp, os.path.join(folder, out), echo=lines.append, **kw)
    return res, lines


def read(folder, *parts):
    with open(os.path.join(folder, *parts), encoding="utf-8") as f:
        return f.read()
