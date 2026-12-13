"""gen.py NAME "r0,r1,.." "a0,a1,..": a small hourglass: drivers (requester chests at their rates)
down x=8, consumers (provider chests at their asks) down x=28, one net."""
import sys, os
name, rs, asks = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(",")
head = '''import Chest from "machines.fk"
module Source<item> box (0, 0) (0, 0) {
  c = Chest<entity=requester-chest> @(0, 0)
  port take: out $item @cells (0, 0)
}
module Box<item> box (0, 0) (0, 0) {
  c = Chest<entity=passive-provider-chest> @(0, 0)
  port fill: in $item @cells (0, 0)
}
'''
lines = [head]
for i, r in enumerate(rs):
    lines.append(f"p{i} = Source<item=iron-plate> @(8, {8 + 2 * i})")
for j, a in enumerate(asks):
    lines.append(f"c{j} = Box<item=iron-plate> @(28, {8 + 2 * j})")
d = ", ".join(f"p{i}.take rate={r}/s" for i, r in enumerate(rs))
c = ", ".join(f"c{j}.fill rate={a}/s" for j, a in enumerate(asks))
lines.append(f"net plates: {d} -> {c}")
os.makedirs(os.path.join("des", name), exist_ok=True)
open(os.path.join("des", name, "design.fk"), "w").write("\n".join(lines) + "\n")
