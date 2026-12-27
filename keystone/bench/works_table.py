# python3.12 works_table.py LOG TAG [every]: stock:taken/wanted a sample, and over all samples of the tag, taken of wanted and made a minute
import sys, re
rows = [l for l in open(sys.argv[1]) if l.startswith(sys.argv[2] + " ")]; k = int(sys.argv[3]) if len(sys.argv) > 3 else 2
get = lambda r, x: tuple(map(int, re.search(rf" {x}=(\d+)/(\d+)/(\d+)", r).groups()))
print(len(rows), "minutes")
for x in re.findall(r" ([\w-]+)=\d+/\d+/\d+", rows[0]):
    v = [get(r, x) for r in rows]
    made = (v[-1][0] - v[0][0] + v[0][1] + sum(b for a, b, c in v[1:-1])) / max(1, len(v) - 1)      # stock change and what was taken between readings
    print(f"{x:25s}", " ".join(str(a) for a, b, c in v[::k]), f"| taken {sum(b for a,b,c in v)}/{sum(c for a,b,c in v)} made {made:.1f}/min")
used = lambda r: {a: float(b) for a, b in re.findall(r" ([\w:-]+)=(\d+)", r.split("|")[1])}
a, b = used(rows[0]), used(rows[-1]); n = max(1, len(rows) - 1)
print("a second:", " ".join(f"{i}={(b[i]-a[i])/n/60:.2f}" for i in b))
print("MW:", " ".join(re.search(r"MW=([\d.]+)", r).group(1) for r in rows[::k]))
