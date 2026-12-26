"""M10d: three silos fed by robots (m10d.fk), on h15.json, off M10b's lines."""
from base import *
SILOS = [(222, -53), (240, -53), (258, -53)]
one = [l for l in open(os.path.join(HERE, "modules", "ents", "yardsilo.ent")).read().split("\n")[1:] if l]
def at(l, k, x, y):
    n, r = l.split(": ", 1); w = r.split(" ", 2); a, b = map(int, w[1].split(",")); return f"{n}{k}: {w[0]} {a + x},{b + y}" + (" " + w[2] if len(w) > 2 else "")
ent("m10_silos", [at(l, k, x, y) for k, (x, y) in enumerate(SILOS) for l in one] + ["port: roboport 230,-45"])
if __name__ == "__main__":
    others = [(read_layout(os.path.join(OUT, n + ".fkp")), (0, 0)) for n in ("m10b", "m10b_frame", "m10b_ore")]; keep = set().union(*(cells(l) for l, _ in others))
    d, lay = district("m10d", box=(200, -58, 290, -40), stands=Stands("h15.json"), keep=keep, others=others, research="all", parts={"m10d": []}); print("on M10b's:", sorted(cells(read_layout(os.path.join(OUT, "m10d.fkp"))) & keep)[:5])
