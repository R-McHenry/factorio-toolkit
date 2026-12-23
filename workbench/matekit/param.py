"""matekit.param: module families whose size is a parameter.

A Family is a module with sizes left open: each size is a `Span` (least, most, step), and `build(**sizes)` is the
procedure that lays the module out for the sizes asked. Two promises make it useful to a router:

  1. Its ports keep their interfaces at EVERY size. Only where the far port stands depends on the size.
  2. The far port moves in a straight line with each size: `reach` gives the place without building anything.

So a router can turn the question round: `fit` takes the gap between two open ports and answers with the sizes that
close it exactly, or says why no size does. `prove` holds a family to both promises by building it.

It does not know what a module is made of. A port is only a pose: a point (in half tiles, on the module's edge) and
the way out (0 north, 1 east, 2 south, 3 west). Two ports kiss on the same point with opposite ways out.
"""
from dataclasses import dataclass, field
from fractions import Fraction
class ParamError(Exception): pass
V = ((0, -1), (1, 0), (0, 1), (-1, 0))
def seen_from(near, far):
    """Pose `far` as travelled to from `near` through the module: (forward, right, quarter turns clockwise)."""
    (x, y), h = near; (u, v), g = far; f = V[(h + 2) % 4]; r = V[(h + 3) % 4]; dx, dy = u - x, v - y
    return dx * f[0] + dy * f[1], dx * r[0] + dy * r[1], (g - h - 2) % 4
@dataclass(frozen=True)
class Span:
    lo: int; hi: int; step: int = 1; default: int = None
    def why_not(self, v):
        if v != int(v): return f'{float(v):g} is not a whole number'
        if v < self.lo: return f'{int(v)} is under the least, {self.lo}'
        if v > self.hi: return f'{int(v)} is over the most, {self.hi}'
        if (v - self.lo) % self.step: return f'{int(v)} is off the step of {self.step} from {self.lo}'
@dataclass
class Family:
    name: str; sizes: dict; build: object; near: str; far: str; pose: object      # pose(module, port name) -> pose
    base: tuple = None; per: dict = None; turn: int = None; _made: dict = field(default_factory=dict)
    def __post_init__(self):
        """Read the straight-line rule off the least size and one step of each size."""
        z = {k: s.lo for k, s in self.sizes.items()}; b = self._measure(z); self.turn = b[2]; self.per = {}
        for k, s in self.sizes.items():
            m = self._measure({**z, k: s.lo + s.step}); self.per[k] = tuple(Fraction(m[i] - b[i], s.step) for i in (0, 1))
        self.base = tuple(b[i] - sum(self.per[k][i] * z[k] for k in z) for i in (0, 1))
    def __call__(self, **sizes):
        """The module at these sizes; a size left out takes its default."""
        for k in sizes:
            if k not in self.sizes: raise ParamError(f'{self.name} has no size {k} (it has {", ".join(self.sizes)})')
        full = {k: sizes.get(k, s.lo if s.default is None else s.default) for k, s in self.sizes.items()}
        for k, v in full.items():
            w = self.sizes[k].why_not(v)
            if w: raise ParamError(f'{self.name}: {k} {w}')
        key = tuple(int(full[k]) for k in self.sizes)
        if key not in self._made: self._made[key] = self.build(**dict(zip(self.sizes, key)))
        return self._made[key]
    def _measure(self, sizes): m = self(**sizes); return seen_from(self.pose(m, self.near), self.pose(m, self.far))
    def reach(self, **sizes):
        """Where the far port stands from the near one, without building: (forward, right, turns), half tiles."""
        full = {k: sizes.get(k, s.lo if s.default is None else s.default) for k, s in self.sizes.items()}
        return tuple(self.base[i] + sum(self.per[k][i] * full[k] for k in full) for i in (0, 1)) + (self.turn,)
    def fit(self, a, b, **fixed):
        """The sizes that make this module span from open port pose `a` to open port pose `b`."""
        (p, h), (q, g) = a, b; want = seen_from((p, (h + 2) % 4), (q, (g + 2) % 4))
        if want[2] != self.turn: raise ParamError(f'{self.name} turns {self.turn} quarters, the gap asks {want[2]}')
        free = [k for k in self.sizes if k not in fixed and any(self.per[k])]; at = [self.base[i] for i in (0, 1)]; got = dict(fixed)
        # more free sizes than the gap can settle: those that push the same way as an earlier one stay at default
        use = []
        for k in free:
            if len(use) < 2 and not (use and self.per[use[0]][0] * self.per[k][1] == self.per[use[0]][1] * self.per[k][0]): use.append(k)
            else: got[k] = self.sizes[k].lo if self.sizes[k].default is None else self.sizes[k].default
        r = [want[i] - at[i] - sum(self.per[k][i] * v for k, v in got.items() if k in self.per) for i in (0, 1)]
        if len(use) == 2:
            (a1, a2), (b1, b2) = self.per[use[0]], self.per[use[1]]; det = a1 * b2 - a2 * b1
            got[use[0]], got[use[1]] = (r[0] * b2 - r[1] * b1) / det, (a1 * r[1] - a2 * r[0]) / det
        elif use:
            c = self.per[use[0]]; i = 0 if c[0] else 1; got[use[0]] = r[i] / c[i]
            if r[1 - i] != c[1 - i] * got[use[0]]: raise ParamError(f'{self.name}: the ports are {abs(float(r[1 - i])) / 2:g} tiles out of line')
        elif any(r): raise ParamError(f'{self.name} has no size that moves its far port')
        for k, v in got.items():
            w = self.sizes[k].why_not(v)
            if w: raise ParamError(f'{self.name}: {k} {w}')
        return {k: int(v) for k, v in got.items()}
    def prove(self, some=6):
        """Build at many sizes: every one must pass its own check and put its port where `reach` said."""
        import itertools
        def pick(s): n = (s.hi - s.lo) // s.step; return sorted({s.lo + s.step * (n * i // (some - 1)) for i in range(some)} | {s.lo + s.step * i for i in range(min(n, 3) + 1)})
        n = 0
        for vs in itertools.product(*map(pick, self.sizes.values())):
            z = dict(zip(self.sizes, vs)); m, r = self._measure(z), self.reach(**z)
            if m != r: raise ParamError(f'{self.name} at {z}: the port stands at {m}, reach says {r}')
            n += 1
        return n
def bridge(families, a, b, **fixed):
    """The first family, in order, that closes the gap: (family, sizes). Says every reason if none does."""
    why = []
    for f in families:
        try: return f, f.fit(a, b, **{k: v for k, v in fixed.items() if k in f.sizes})
        except ParamError as e: why.append(str(e))
    raise ParamError('nothing spans this gap: ' + '; '.join(why))
