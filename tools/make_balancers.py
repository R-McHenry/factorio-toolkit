"""Write the Balancer piece's templates (fkcore/data/balancers, ``fkcore.balance``), each laid by
the router and judged before it is kept.

An N-belt balancer here is the omega network: columns of splitters on pairs of belts (pairs one
free row apart, or two where the router needs the room to cross), and between columns a perfect shuffle, each wire
a 1->1 net that ``route.route_layout`` lays with its own crossings. log2(N) columns balance (each
input's items reach every output in the same share); 2 log2(N) - 1 are throughput-unlimited too.
With ``mix``, each output then goes through a lane mixer (a splitter whose two outputs side-load
one belt from opposite sides). For each template the gap between columns is the smallest that
routes every wire with no check line, and the template is kept only when the judge agrees:
balanced, lane-balanced with mix, throughput-unlimited unless small (by max-flow over every pair
of equal-size subsets).

    python tools/make_balancers.py            # every size, mix and small
    python tools/make_balancers.py 4          # the 4-belt ones only
"""
from __future__ import annotations

import math
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fkcore import balance, connect, expand, lanes, lang, route  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from fkcore.elaborate import elaborate  # noqa: E402

PITCH = 3
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fkcore", "data",
                   "balancers")
_D = {0: "N", 4: "E", 8: "S", 12: "W"}


def row(i):
    return (i // 2) * PITCH + i % 2


def shuffle(p, k):
    return ((p << 1) | (p >> (k - 1))) & ((1 << k) - 1)


def column(n, x, s, last, mix):
    """A splitter column at x: input belts at x-1 (``i`` names on the first column, the wires'
    ends on the rest), splitters at x, output belts at x+1."""
    lines = []
    for i in range(n):
        lines.append(f"transport-belt {x - 0.5} {row(i) + 0.5} E as=i{i}")
    for j in range(n // 2):
        lines.append(f"splitter {x + 0.5} {row(2 * j) + 1.0} E")
    for i in range(n):
        lines.append(f"transport-belt {x + 1.5} {row(i) + 0.5} E as=o{i}")
    return lines


def mixer(X, Y):
    """A lane mixer whose input belt stands at X, Y (heading east): ``i`` in, ``o`` out."""
    c = lambda v: v + 0.5  # noqa: E731
    return [f"transport-belt {c(X)} {c(Y)} E as=i",
            f"splitter {c(X + 1)} {Y + 1.0} E",
            f"transport-belt {c(X + 2)} {c(Y)} E",
            f"transport-belt {c(X + 3)} {c(Y)} S",
            f"transport-belt {c(X + 2)} {c(Y + 1)} S",
            f"transport-belt {c(X + 2)} {c(Y + 2)} E",
            f"transport-belt {c(X + 3)} {c(Y + 2)} N",
            f"transport-belt {c(X + 3)} {c(Y + 1)} E",
            f"transport-belt {c(X + 4)} {c(Y + 1)} E as=o"]


def lay(n, cols, gap, mix, cat):
    """(entity rows [(name, x, y, dir, ug, as)], failed nets, check lines): the routed balancer."""
    k = n.bit_length() - 1
    d = tempfile.mkdtemp(prefix="fkbal-")
    src, parts = [], {}
    xs = [1 + s * (gap + 3) for s in range(cols)]
    for s, x in enumerate(xs):
        parts[f"c{s}"] = column(n, x, s, s == cols - 1, mix)
    mx = xs[-1] + 2 + gap
    if mix:
        for i in range(n):
            parts[f"m{i}"] = mixer(mx, 4 * i - 2)
    for name, lines in parts.items():
        with open(os.path.join(d, f"{name}.txt"), "w", encoding="utf-8") as fh:
            fh.write("positions centre\n" + "\n".join(lines) + "\n")
        src.append(f'{name} = Literal<file="{name}.txt"> @(0, 0)')
    for s in range(cols - 1):
        for i in range(n):
            src.append(f"net w{s}_{i} items iron-plate: c{s}.o{i} -> c{s + 1}.i{shuffle(i, k)}")
    if mix:
        for i in range(n):
            src.append(f"net x{i} items iron-plate: c{cols - 1}.o{i} -> m{i}.i")
    path = os.path.join(d, "main.fk")
    text = "\n".join(src) + "\n"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    f = lang.parse(text, path)
    flat = elaborate(f, dict(f.modules), cat)
    layout, _notes = expand.expand_factory(flat, cat)
    # the wires stay between the first column's outputs and the last column's inputs (or the
    # mixers'), so nothing stands behind an input end or in front of an output end
    top = max(row(n - 1), 4 * n - 2 if mix else 0)
    # the router may thread a wire through the last column's free rows and back (the 8-belt
    # pieces need it), but nothing stands where an output leaves: the tiles east of each output
    # belt are kept free
    east = mx + 6 if mix else xs[-1] + 4
    box = (xs[0] + 2, -max(5, n), east, top + max(4, n))
    if mix:
        keep = {(mx + 5 + j, 4 * i - 1) for i in range(n) for j in range(2)}
    else:
        keep = {(xs[-1] + 2 + j, row(i)) for i in range(n) for j in range(2)}
    r = route.route_layout(flat, layout, cat, bounds=box, blocked=keep)
    rep = connect.connect(r.layout, cat, connect.endpoints(flat))
    # the template's own ends: the first column's inputs, the last column's (or mixers') outputs
    ends = {}
    for i in range(n):
        ends[(xs[0] - 0.5, row(i) + 0.5)] = f"i{i}"
        ends[(mx + 4.5, 4 * i - 2 + 1.5) if mix else (xs[-1] + 1.5, row(i) + 0.5)] = f"o{i}"
    rows = []
    for e in r.layout.entities.values():
        rows.append((e.name, e.x, e.y, e.dir, e.attrs.get("ug"), ends.get((e.x, e.y))))
    return rows, dict(r.failed), [str(c) for c in rep.checks]


def text_of(rows, n, cols, gap, mix, pitch=3):
    x0 = min(r[1] for r in rows)
    y0 = min(r[2] for r in rows)
    # the top-left tile of the frame at 0, 0: belts and undergrounds centre on .5, a splitter
    # heading east on a whole y
    ox = min(r[1] - 0.5 for r in rows)
    oy = min(r[2] - (1.0 if r[0].endswith("splitter") else 0.5) for r in rows)
    del x0, y0
    out = [f"# Balancer: {n} belts in (west edge, i0 north) and {n} out (east edge, o0 north), "
           f"{cols} splitter column{'s' if cols != 1 else ''}, gap {gap}, pitch {pitch}"
           + (", a lane mixer on each output" if mix else "")
           + ". Laid by tools/make_balancers.py (the router lays the wires).",
           "positions centre"]
    for name, x, y, d, ug, as_ in sorted(rows, key=lambda r: (r[1], r[2], r[0])):
        line = f"{name} {x - ox:g} {y - oy:g} {_D[d]}"
        if ug:
            line += f" ug={ug}"
        if as_:
            line += f" as={as_}"
        out.append(line)
    return "\n".join(out) + "\n"


def verify(path, n, mix, small, cat):
    """(balanced, lane-balanced, unlimited, short, size) of a written template, read back as a
    Literal's entities."""
    from fkcore import literal
    ents, size, _origin = literal.import_entities(path, "b", cat, None, [])
    lg = lanes.build(ents, cat)
    names = literal.names_of(path, ents, None)
    ins = [names[f"i{i}"] for i in range(n)]
    outs = [names[f"o{i}"] for i in range(n)]
    m = balance.split_matrix(lg, ins, outs)
    belt = [[sum(m[(i, a)][(o, b)] for a in "LR" for b in "LR") / 2 for o in outs] for i in ins]
    lane = [m[(i, a)][(o, b)] for i in ins for a in "LR" for o in outs for b in "LR"]
    even = all(abs(v - 1 / n) < 1e-9 for r in belt for v in r)
    lane_even = all(abs(v - 1 / (2 * n)) < 1e-9 for v in lane)
    tu, short = balance.unlimited(lg, ins, outs)
    return even, lane_even, tu, len(short), size


def _size(rows):
    xs = [r[1] for r in rows]
    ys = [r[2] for r in rows]
    return (math.ceil(max(xs)) - math.floor(min(xs)), math.ceil(max(ys)) - math.floor(min(ys)))


def make(n, mix, small, cat, gaps=range(2, 13), pitches=(3, 4)):
    """Every pitch (rows from one splitter pair to the next) and gap is routed; of those that
    route every wire with no check line, the smallest frame (then the fewest underground ends) is
    written and judged, the next one if the judge disagrees."""
    global PITCH
    k = n.bit_length() - 1
    cols = k if small or n == 2 else 2 * k - 1
    clean = []
    for pitch in pitches:
        for gap in (gaps if cols > 1 else [2]):
            PITCH = pitch
            t0 = time.time()
            rows, failed, checks = lay(n, cols, gap, mix, cat)
            if failed or checks:
                print(f"  {n} belts, {cols} cols, pitch {pitch}, gap {gap}: {len(failed)} "
                      f"failed, {len(checks)} checks ({time.time() - t0:.1f}s)")
                continue
            w, h = _size(rows)
            clean.append((w * h, sum(1 for r in rows if r[4]), pitch, gap, rows))
        if cols == 1:
            break
    path = os.path.join(OUT, balance.template_name(n, mix, small))
    for _area, _ugs, pitch, gap, rows in sorted(clean, key=lambda c: c[:4]):
        t0 = time.time()
        os.makedirs(OUT, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text_of(rows, n, cols, gap, mix, pitch))
        even, lane_even, tu, short, size = verify(path, n, mix, small, cat)
        ok = even and (lane_even or not mix) and (tu or small)
        print(f"{os.path.basename(path)}: {cols} cols, pitch {pitch}, gap {gap}, size {size}, "
              f"{sum(1 for r in rows if r[0].endswith('splitter'))} splitters, "
              f"{sum(1 for r in rows if r[4])} ug ends; balanced {even}, lane-balanced "
              f"{lane_even}, throughput-unlimited {tu} ({short} subset pairs short)"
              f" -> {'kept' if ok else 'NOT KEPT'} ({time.time() - t0:.1f}s)")
        if ok:
            return True
        os.remove(path)
    print(f"  {n} belts mix={mix} small={small}: no pitch and gap routes")
    return False


if __name__ == "__main__":
    cat = Catalog.load()
    args = [a for a in sys.argv[1:] if a.isdigit()]
    only = [a for a in sys.argv[1:] if not a.isdigit()]     # plain | mix | small | mix-small
    sizes = [int(a) for a in args] or list(balance.SIZES)
    for n in sizes:
        for small in ((False,) if n == 2 else (False, True)):
            for mix in (False, True):
                word = "-".join(w for w, on in (("mix", mix), ("small", small)) if on) or "plain"
                if only and word not in only:
                    continue
                make(n, mix, small, cat)
                sys.stdout.flush()
