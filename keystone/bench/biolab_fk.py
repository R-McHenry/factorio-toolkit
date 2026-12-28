"""Writes keystone/blocks/biolabs.fk (the lane assignment in one place). python3.12 keystone/bench/biolab_fk.py"""
import os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# belt row -> (left lane, right lane); rows 2 and 10 are the near belts, and row 2 is the one with the sweep (rot)
ROWS = [(2, "agricultural", "space"), (1, "automation", "logistic"), (0, "chemical", "military"),
        (10, "production", "utility"), (11, "metallurgic", "electromagnetic"), (12, "cryogenic", "promethium")]
ORDER = [(r, a, b) for r, a, b in sorted(ROWS)]
params = ", ".join(f"r{r}a = {a}-science-pack, r{r}b = {b}-science-pack" for r, a, b in ORDER)
args = ", ".join(f"r{r}a=$r{r}a, r{r}b=$r{r}b" for r, _, _ in ORDER)
def seg(name, ent, extra_param, extra_arg):
    o = [f"module {name}<{extra_param}belt = transport-belt, under = underground-belt, {params}> box (0, 0) (6, 12) {{",
         f'  c = Literal<file="ents/{ent}", belt=$belt, under=$under{extra_arg}> @(0, 0)',
         "  a = BiolabFeed @(2, 6)"]
    for r, _, _ in ORDER:
        o += [f"  port r{r}a_i, r{r}b_i: in $r{r}a | $r{r}b @(0, {r}, w)",
              f"  port r{r}a_o, r{r}b_o: out $r{r}a | $r{r}b @(6, {r}, e)"]
    for r, _, _ in ORDER:
        for l in "ab":
            o.append(f"  net n{r}{l}: r{r}{l}_i -> r{r}{l}_o, a.feed")
    o.append("}")
    return "\n".join(o)
def stack(name, cell, extra_param, extra_arg):
    o = [f"# n labs in a row.", f"module {name}<n = 1, {extra_param}belt = transport-belt, under = underground-belt, {params}> box (0, 0) (7 * $n - 1, 12) {{",
         f"  row = Stack<cell={cell}, belt=$belt, under=$under{extra_arg}, {args}, n=$n, along=r0a_o> @(0, 0)"]
    for r, _, _ in ORDER:
        o.append(f"  port r{r}a, r{r}b: in $r{r}a | $r{r}b @(0, {r}, w)")
    for r, _, _ in ORDER:
        for l in "ab":
            o.append(f"  net n{r}{l}_: r{r}{l} -> row[0].r{r}{l}_i")
    o.append("}")
    return "\n".join(o)
head = open(os.path.join(K, "bench", "biolab_head.txt")).read()
src = head + "\nimport Lab from \"machines.fk\"\n\n# the lab's taker for the judge: a biolab is 5 x 5 and its hands are the segment's own\n" \
    "module BiolabFeed box (-2, -2) (2, 2) {\n  port feed: in @cells box (-2, -2) (2, 2)\n}\n\n" \
    + seg("BiolabSeg", "biolab_seg.ent", "", "") + "\n\n" + seg("BiolabModSeg", "biolab_segm.ent", "mod = productivity-module, ", ", module=$mod") + "\n\n" \
    + stack("Biolabs", "BiolabSeg", "", "") + "\n\n" + stack("BiolabsModules", "BiolabModSeg", "mod = productivity-module, ", ", mod=$mod") + "\n"
open(os.path.join(K, "blocks", "biolabs.fk"), "w").write(src)
print("written")
