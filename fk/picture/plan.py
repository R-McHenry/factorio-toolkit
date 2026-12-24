"""``fk draw LAYOUT`` and the ``draw`` call (V10): a layout as a plan, an SVG file made without a game.

A plan is for reading a design, not for seeing the game: every entity is its cells in a colour of its kind; a belt has its
direction and a hand its reach; a machine has its recipe, a train stop its name; rails are their curves. Modules are
outlined with their names. Everything has its key as a tooltip.
"""
from __future__ import annotations

# TEST: V10 tests/test_picture_plan.py what is drawn, the box, the blocks, that it is well-formed

import math
import os
from dataclasses import dataclass
from xml.sax.saxutils import escape, quoteattr

from ..facts.quality import base
from ..geom.cells import side_step
from ..report import Misuse, Result

__all__ = ["Drawing", "draw"]

#: kind -> (fill, edge)
COLOURS = {"machine": ("#dbe6f3", "#44688f"), "smelter": ("#f3ddcc", "#9a5a2c"), "chest": ("#e8d5a8", "#7d6325"),
           "power": ("#efe3b0", "#8a7415"), "fluid": ("#cfe5e6", "#2f7378"), "robot": ("#dcd6ee", "#5f4f97"),
           "defence": ("#efcccc", "#983c3c"), "beacon": ("#e6d3ea", "#7d4b88"), "other": ("#e2e4e8", "#646b76")}
TYPES = {"assembling-machine": "machine", "lab": "machine", "rocket-silo": "machine", "mining-drill": "machine", "furnace": "smelter",
         "container": "chest", "logistic-container": "chest", "infinity-container": "chest", "electric-pole": "power",
         "generator": "power", "solar-panel": "power", "accumulator": "power", "reactor": "power", "boiler": "power",
         "burner-generator": "power", "power-switch": "power", "electric-energy-interface": "power", "storage-tank": "fluid",
         "pump": "fluid", "offshore-pump": "fluid", "heat-pipe": "fluid", "roboport": "robot", "ammo-turret": "defence",
         "electric-turret": "defence", "fluid-turret": "defence", "artillery-turret": "defence", "wall": "defence", "gate": "defence",
         "land-mine": "defence", "beacon": "beacon"}
BELTS = {"transport-belt", "underground-belt", "splitter", "loader", "loader-1x1", "linked-belt", "lane-splitter"}
PIPES = {"pipe", "pipe-to-ground"}
#: the colours belts, and the blocks of rails, are told apart by
HUES = ("#c98a2b", "#3f7fb5", "#5f9a4b", "#a8547f", "#7a67b8", "#b9603a", "#2f8f86", "#8c7b2c", "#5b7fa6", "#9a5b9c")
SIGNALS = {"rail-signal": "#1d8a4a", "rail-chain-signal": "#2a62d8"}
INK, PALE, GRID = "#23272e", "#8b929d", "#eceef1"
#: heading (0 to 7) -> which way a track runs
WAY = ((0, -1), (1, -2), (1, -1), (2, -1), (1, 0), (2, 1), (1, 1), (1, 2))


@dataclass(frozen=True)
class Drawing(Result):
    """What the call returns (V10)."""
    path: str = ""
    box: tuple = (0, 0, 0, 0)       # the cells shown (G5)
    entities: int = 0               # drawn
    svg: str = ""


def _n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if v % 1 else f"{v:.0f}"


def _rect(x0, y0, x1, y1, r=0.0, **kw):
    return f'<rect x="{_n(x0)}" y="{_n(y0)}" width="{_n(x1 - x0)}" height="{_n(y1 - y0)}"' + (f' rx="{_n(r)}"' if r else "") + _attrs(kw)


def _attrs(kw):
    return "".join(f" {k.replace('_', '-')}={quoteattr(str(v))}" for k, v in kw.items())


def _words(text, x0, y0, x1, y1, colour=INK, most=0.95):
    """A name set in lines inside a rectangle, as large as fits."""
    words = str(text).replace("-", " ").split()
    best = None
    for n in range(1, len(words) + 1):
        per = math.ceil(len(words) / n)
        rows = [" ".join(words[i:i + per]) for i in range(0, len(words), per)]
        size = min(most, (x1 - x0) * 0.92 / (0.56 * max(map(len, rows))), (y1 - y0) * 0.9 / (1.12 * len(rows)))
        if best is None or size > best[0]:
            best = size, rows
    size, rows = best
    if size < 0.16:
        return ""
    y = (y0 + y1) / 2 - 1.12 * size * (len(rows) - 1) / 2 + 0.36 * size
    return "".join(f'<text x="{_n((x0 + x1) / 2)}" y="{_n(y + 1.12 * size * i)}" font-size="{size:.2f}" text-anchor="middle" fill="{colour}">'
                   f"{escape(r)}</text>" for i, r in enumerate(rows))


class _Plan:
    def __init__(self, layout, box, blocks, modules, cat, grow=False):
        self.lay, self.cat, self.box = layout, cat, box
        self.low, self.mid, self.top = [], [], []           # what lies under, the things, and what is written over them
        self.count, self.hue = 0, {}
        self.names = []                                     # where the names of stops are written
        x0, y0, x1, y1 = box
        rails = []
        for key, e in sorted(layout.entities.items()):
            cells = [tuple(map(int, c)) for c in layout.cells(cat, e)]
            if not any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in cells):
                continue
            self.count += 1
            name = base(e.name)
            if cat.is_rail(name):
                rails.append((key, e))
                continue
            xs, ys = [c[0] for c in cells], [c[1] for c in cells]
            self.one(key, e, name, (min(xs), min(ys), max(xs) + 1, max(ys) + 1))
        self.rails(rails, blocks)
        if grow and self.names:                             # room for the names of stops at the edge
            a, b, c, d = zip(*self.names)
            self.box = (min(x0, math.floor(min(a))), min(y0, math.floor(min(b))), max(x1, math.ceil(max(c)) - 1), max(y1, math.ceil(max(d)) - 1))
        if modules:
            self.modules()

    def net_hue(self, net):
        return HUES[self.hue.setdefault(net, len(self.hue)) % len(HUES)]

    def one(self, key, e, name, r):
        x0, y0, x1, y1 = r
        kind = self.cat.entity(name).get("type")
        attrs, d = dict(e.attrs), int(getattr(self.lay.dir(e), "d", self.lay.dir(e)) or 0)
        what = attrs.get("recipe") or attrs.get("station") or attrs.get("item")
        tip = f"<title>{escape(f'{key}  {e.name} {x0},{y0}' + (f'  {what}' if what else ''))}</title>"
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        fx, fy = side_step("nesw"[d // 4 % 4])
        if kind in BELTS:
            hue = self.net_hue(e.owner)
            a = f"M{_n(cx - fx * .2 - fy * .24)} {_n(cy - fy * .2 - fx * .24)}L{_n(cx + fx * .24)} {_n(cy + fy * .24)}L{_n(cx - fx * .2 + fy * .24)} {_n(cy - fy * .2 + fx * .24)}"
            if kind == "underground-belt":
                out = attrs.get("type") == "output" or attrs.get("ug") == "out"
                s = -1 if out else 1                        # the half that goes under is dark
                self.mid.append(f"<g>{tip}{_rect(x0, y0, x1, y1, fill=hue, fill_opacity=.45)}/>"
                                f'<path d="M{_n(cx + s * fx * .25 - fy * .5)} {_n(cy + s * fy * .25 - fx * .5)}L{_n(cx + s * fx * .25 + fy * .5)} '
                                f'{_n(cy + s * fy * .25 + fx * .5)}" stroke="{hue}" stroke-width=".5"/><path d="{a}" class="a"/></g>')
                return
            self.mid.append(f"<g>{tip}{_rect(x0, y0, x1, y1, fill=hue, fill_opacity=.8 if kind == 'splitter' else .45)}/>"
                            f'<path d="{a}" class="a"/></g>')
        elif kind == "inserter":
            pick, drop = self.reach(e, name, d)
            (ax, ay), (bx, by) = [(cx + (p[0] - x0) * .72, cy + (p[1] - y0) * .72) for p in (pick, drop)]
            ux, uy = (bx - ax), (by - ay)
            n = math.hypot(ux, uy) or 1
            ux, uy = ux / n, uy / n
            self.top.append(f'<g>{tip}<path d="M{_n(ax)} {_n(ay)}L{_n(bx - ux * .2)} {_n(by - uy * .2)}" stroke="{INK}" stroke-width=".13"/>'
                            f'<path d="M{_n(bx)} {_n(by)}L{_n(bx - ux * .38 - uy * .2)} {_n(by - uy * .38 + ux * .2)}L{_n(bx - ux * .38 + uy * .2)} '
                            f'{_n(by - uy * .38 - ux * .2)}Z" fill="{INK}"/><circle cx="{_n(cx)}" cy="{_n(cy)}" r=".2" fill="{INK}"/></g>')
        elif kind in PIPES:
            self.mid.append(f"<g>{tip}{_rect(x0 + .2, y0 + .2, x1 - .2, y1 - .2, .15, fill=COLOURS['fluid'][1], fill_opacity=.55 if kind == 'pipe' else .9)}/></g>")
        elif name in SIGNALS:
            self.top.append(f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r=".55" fill="{SIGNALS[name]}" stroke="#fff" stroke-width=".12">{tip}</circle>')
        elif kind == "train-stop":
            rx, ry = side_step("nesw"[(d // 4 + 1) % 4])          # its name on the side away from the track
            tx, ty = (cx + rx * 1.4, cy + .7) if rx else (cx, y1 + 1.7 if ry > 0 else y0 - .5)
            anchor = "start" if rx > 0 else "end" if rx < 0 else "middle"
            wide = 1.1 * len(str(attrs.get("station") or "stop"))
            left = tx - (wide if rx < 0 else 0 if rx > 0 else wide / 2)
            self.names.append((left, ty - 1.6, left + wide, ty + .4))
            self.top.append(f"<g>{tip}{_rect(x0 + .2, y0 + .2, x1 - .2, y1 - .2, .3, fill='#b83232')}/>"
                            f'<text x="{_n(tx)}" y="{_n(ty)}" font-size="1.9" font-weight="600" text-anchor="{anchor}" fill="{INK}" '
                            f'stroke="#fff" stroke-width=".5" paint-order="stroke">{escape(str(attrs.get("station") or "stop"))}</text></g>')
        else:
            fill, edge = COLOURS[TYPES.get(kind, "other")]
            small = max(x1 - x0, y1 - y0) == 1
            pad = .14 if small else .08
            body = _rect(x0 + pad, y0 + pad, x1 - pad, y1 - pad, .12 if small else .3, fill=fill, stroke=edge, stroke_width=.1)
            say = "" if small else _words(base(what) if what else name, x0 + pad, y0 + pad, x1 - pad, y1 - pad)
            self.mid.append(f"<g>{tip}{body}/>{say}</g>")

    def reach(self, e, name, d):
        """The cells a hand takes from and drops on."""
        from ..facts import arms
        x, y = self.lay.xy(e)
        return arms.tiles(name, d, dict(e.attrs), (int(x), int(y))) or ((x, y), (x, y))

    def rails(self, rows, blocks):
        if not rows:
            return
        from ..rail import track as T
        from ..rail.drive import Ways
        ways = Ways(self.lay, self.cat)
        block = {}
        if blocks:
            from ..rail.signals import Yard, axis
            cuts = {axis(j) for j in {i for on in ways.on for i in (on, on.back)} if ways.signal(j)}
            block = Yard(ways.pieces, {}, {}).blocks(cuts)
        hue = {}
        for key, e in rows:
            p = ways.pieces.get(key)
            if p is None:
                continue
            a, b = T.ends_of(p)
            pts = []
            for j in (a, b):                                # each end heads out: the curve comes in the other way
                ux, uy = WAY[j.h % 8]
                s = (1 if j.h < 8 else -1) / math.hypot(ux, uy) * p.length / 3
                pts.append((j.x - ux * s, j.y - uy * s))
            path = f"M{a.x} {a.y}C{_n(pts[0][0])} {_n(pts[0][1])} {_n(pts[1][0])} {_n(pts[1][1])} {b.x} {b.y}"
            tip = f"<title>{escape(f'{key}  {e.name}')}</title>"
            colour = HUES[hue.setdefault(block[key], len(hue)) % len(HUES)] if block else "#6d747f"
            self.low.append(f'<path d="{path}" stroke="{colour}" class="r">{tip}</path>')
            self.mid.insert(0, f'<path d="{path}" class="i"/>')

    def modules(self):
        rows = sorted((r for r in self.lay.insts.values() if isinstance(r.area, tuple) and len(r.area) == 4
                       and not isinstance(r.area[0], tuple) and r.kind != "literal"), key=lambda r: r.path)
        for r in rows:
            deep = r.path.count("/")
            x0, y0, x1, y1 = r.area
            if (x1 - x0 + 1) * (y1 - y0 + 1) < 12 or deep > 2:
                continue
            ps = [_turned(x, y, r.rot) for x, y in ((x0, y0), (x1, y1))]
            a0, a1 = sorted(p[0] + r.x for p in ps)
            b0, b1 = sorted(p[1] + r.y for p in ps)
            self.top.append(_rect(a0, b0, a1 + 1, b1 + 1, fill="none", stroke=PALE, stroke_width=.14 if deep else .2,
                                  stroke_dasharray=".5 .4") + "/>")
            if not deep:
                self.label(r.path, a0, b0, a1 + 1, b1 + 1)

    def label(self, name, a0, b0, a1, b1):
        """A module's name: above its box, or where another name stands there, below it or smaller, and never past the edge."""
        x0, _y0, x1, _y1 = self.box
        spots = []
        for size in (1.3, 1.0, .8):
            wide = .62 * size * len(name)
            for y in (b0 - .35, b1 + .95 * size):
                for x in (a0 + .25, a1 - wide):
                    x = max(x0 + .2, min(x, x1 + .8 - wide))
                    spots.append((x, y, size, (x, y - .85 * size, x + wide, y + .25 * size)))
        x, y, size, at = next((s for s in spots if not any(s[3][0] < c and s[3][2] > a and s[3][1] < d and s[3][3] > b
                                                           for a, b, c, d in self.names)), spots[0])
        self.names.append(at)
        self.top.append(f'<text x="{_n(x)}" y="{_n(y)}" font-size="{size}" fill="{PALE}" stroke="#fff" stroke-width=".35" '
                        f'paint-order="stroke">{escape(name)}</text>')

    def svg(self, zoom):
        x0, y0, x1, y1 = self.box
        w, h = x1 - x0 + 1, y1 - y0 + 1
        step = 10 if max(w, h) <= 200 else 50
        grid = "".join(f'<path d="M{x} {y0}V{y1 + 1}"/>' for x in range(-(-x0 // step) * step, x1 + 2, step)) \
            + "".join(f'<path d="M{x0} {y}H{x1 + 1}"/>' for y in range(-(-y0 // step) * step, y1 + 2, step))
        size = 1.1 if step == 10 else 3
        marks = "".join(f'<text x="{x + .2}" y="{_n(y0 + size)}">{x}</text>' for x in range(-(-x0 // step) * step, x1 + 1, step)) \
            + "".join(f'<text x="{_n(x0 + .2)}" y="{_n(y - .2)}">{y}</text>' for y in range(-(-(y0 + 2) // step) * step, y1 + 1, step))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(w * zoom)}" height="{_n(h * zoom)}" viewBox="{x0} {y0} {w} {h}" '
                f'font-family="system-ui, sans-serif"><style>.a{{fill:none;stroke:#fff;stroke-width:.16}}.r{{fill:none;stroke-width:1.7}}'
                f'.i{{fill:none;stroke:#fff;stroke-width:1.05;stroke-opacity:.75}}</style>{_rect(x0, y0, x1 + 1, y1 + 1, fill="#fff")}/>'
                f'<g stroke="{GRID}" stroke-width=".08">{grid}</g><g font-size="{size}" fill="{PALE}">{marks}</g>'
                + "".join(self.low) + "".join(self.mid) + "".join(self.top) + "</svg>\n")


def _turned(x, y, k):
    for _ in range(k % 4):
        x, y = -y, x
    return x, y


def draw(layout, path=None, *, box=None, zoom=12, blocks=False, modules=True, catalog=None) -> Drawing:
    """Draw a layout as a plan, an SVG file (V10). No game is needed.

    ``path``: the file to write; without one the drawing is only returned (``.svg``). ``box``: the cells to show (X0, Y0, X1, Y1),
    by default all that stands and 2 more. ``zoom``: pixels a cell. ``blocks``: rails in colours by the block their
    signals put them in. ``modules``: outline the modules and name the outermost."""
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    if not layout.entities:
        raise Misuse("the layout is empty: there is nothing to draw")
    grow = box is None
    if grow:
        x0, y0, x1, y1 = layout.box(catalog)
        box = x0 - 2, y0 - 2, x1 + 2, y1 + 2
    p = _Plan(layout, tuple(int(v) for v in box), blocks, modules, catalog, grow)
    text = p.svg(zoom)
    if path:
        path = os.path.abspath(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return Drawing(path=path or "", box=p.box, entities=p.count, svg=text,
                   lines=(f"plan: {path or 'not written'}, {p.count} entities, cells {','.join(map(str, p.box))}",))
