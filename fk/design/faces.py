"""Interfaces, faces and mating (SPEC part 17, M45-M49).

An interface is a named row of lanes. A module puts it on one of its edges as a ``plug`` or a
``socket``, a *face*, and has the ports the interface says, there. So whether two modules fit is
settled by their faces' names, without trying the pair.

This file knows geometry and names only: which faces can meet (``Face.meets``), where an instance
stands when one of its faces meets another (``place``), what size reaches a second one (``fit``),
and which nets follow where faces have met (``join``). The ports a face makes are ordinary ports,
and the nets are ordinary nets: nothing after elaboration knows of faces.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from fractions import Fraction

from ..geom import cells as C
from ..lang import expr as X
from ..lang import syntax as S
from . import model as M

SIDES = "nesw"
FIT = "fit"


@dataclass(frozen=True)
class Face:
    """A face where it stands: ``lanes`` is ((name, tile, (x, y), (x, y)), ...) in the module's
    cells: the first cell a lane crosses the edge of and the last, one cell for a belt, two for a
    track (RL5)."""
    name: str
    role: str
    interface: str                 # as written, for messages
    id: tuple                      # (file, name, parameter values): what must agree to meet
    side: str
    lanes: tuple
    even: bool                     # the interface is its own mate (M46)
    limits: tuple = ()             # ((lane, text or None), ...): the lanes written `limited` (N8)
    wide: int = 1                  # the tiles of a lane: 2 where they are tracks, a rail port (RL5)
    row: object = field(default=None, compare=False)            # the interface as a parameter's value (M50)

    def limited(self, lane):
        """The words `limited "TEXT"` a net on this lane carries."""
        got = dict(self.limits)
        return {"limited": True, "limit": got[lane]} if lane in got else {}

    @property
    def width(self):
        return self.lanes[-1][1] + self.wide - 1

    def meets(self, other, inside=False) -> bool:
        """Whether this face can meet ``other``: of a module beside it, or, ``inside``, of the
        module that holds it (there the two are one edge, crossed the same way)."""
        return self.id == other.id and (self.even or (self.role == other.role) == inside)

    def partner(self, other, inside=False):
        """The lanes of ``other`` that this face's lanes meet, in this face's order. Two faces of
        one role run opposite ways round, so the first lane of one meets the last of the other."""
        if (self.role == other.role) == inside:
            return other.lanes
        at = {ln[1] + self.wide - 1: (*ln[:2], ln[3], ln[2]) for ln in other.lanes}
        return tuple(at[self.width - ln[1]] for ln in self.lanes)

    def words(self):
        return f"a {self.interface} {self.role}"


def _turn(k, x, y):
    for _ in range(k % 4):
        x, y = -y, x
    return x, y


def _way(way, role):
    return way if role == "plug" else {"in": "out", "out": "in", "both": "both"}[way]


def _quiet(el, fn):
    """``fn()`` with the values and findings it reports dropped: a look, not an elaboration."""
    v, f = len(el.values), len(el.findings)
    try:
        return fn()
    finally:
        del el.values[v:]
        del el.findings[f:]


def _env(el, params, vals, file, where=""):
    env = {}
    for p in params:
        env[p.name] = vals[p.name] if p.name in vals else \
            el.value(p.default, env, where, p.line, file=file) if p.has_default \
            else X.Unset((p.name,))
    return env


def _number(e, env):
    """An expression's exact value, a fraction too: ``fit`` looks between the whole sizes."""
    return X.evaluate(e, X.numbers(env))


def taken(mod) -> list:
    """M50: the parameters of a module that name the interface of its faces."""
    return list(dict.fromkeys(st.kind[1:] for st in mod.body if isinstance(st, S.Face) and st.kind.startswith("$")))


def named(el, mod, env, where, line, file) -> bool:
    """M50: whether each of them does name one; where not, it is said, and nothing of the module is placed."""
    bad = [p for p in taken(mod) if not hasattr(env.get(p), "tiles")]
    for p in bad:
        if not isinstance(env.get(p), X.Unset):                 # that one is said already (M11)
            el.find("no-interface", where, f"{p}={env.get(p)} is not an interface where it is written: {mod.name}'s "
                    f"faces take ${p} for theirs (M50)", line, file, advice=f"<{p}=NAME>, of an interface the file writes or imports")
    return not bad


def given(el, value, file):
    """An interface named from outside the source, as ``Name`` or ``Name<param=value>``: what an ``Instance`` keeps of it (M50)."""
    if not isinstance(value, str) or hasattr(value, "tiles"):
        return value
    from .elaborate import row
    name, _, rest = value.partition("<")
    at = {s.interfaces[name] for f, s in sorted(el.source.scopes.items(), key=lambda kv: kv[0] != file) if name in s.interfaces}
    here = el.source.scopes[file].interfaces.get(name) or el.source.scopes[el.source.top].interfaces.get(name)
    if here is None and len(at) != 1:
        return value
    vals = dict(kv.split("=", 1) for kv in rest.rstrip(">").split(", ") if "=" in kv)
    whole = lambda v: int(v) if v.lstrip("-").isdigit() else v                                          # noqa: E731
    return row(name, *(here or at.pop()), {k: whole(v) for k, v in vals.items()})


def interface(el, st: S.Face, file, env):
    """(interface, its environment, its id) of a written face, or None where there is no such."""
    if st.kind.startswith("$"):                                 # M50
        r = env.get(st.kind[1:])
        if not hasattr(r, "tiles"):
            return None
        ifile, idef = el.source.scopes[r.file].interfaces[r.name]
        ienv = _env(el, idef.params, r.vals, ifile, st.name)
        return idef, ienv, (ifile, idef.name, tuple(sorted((k, str(v)) for k, v in ienv.items())))
    got = el.source.scopes[file].interfaces.get(st.kind)
    if got is None:
        return None
    ifile, idef = got
    vals = {k: el.value(v, env, st.name, st.line, file=file) for k, v in st.args}
    ienv = _env(el, idef.params, vals, ifile, st.name)
    return idef, ienv, (ifile, idef.name, tuple(sorted((k, str(v)) for k, v in ienv.items())))


def _even(idef, ienv, el):
    """M46: the row read from the other side is the same row, so any two of its faces meet."""
    w = idef.lanes[-1].at
    row = [(ln.at, ln.way, tuple(tuple(sorted(str(el.value(i, ienv)) for i in lane))
                                 for lane in ln.items)) for ln in idef.lanes]
    back = sorted((w - t, _way(way, "socket"), items) for t, way, items in row)
    return sorted(row) == back


def face_of(el, st: S.Face, file, env):
    """The ``Face`` a statement makes at these parameter values, or None (nothing reported)."""
    def look():
        got = interface(el, st, file, env)
        if got is None:
            return None
        idef, ienv, fid = got
        x, y = _number(st.at.cell[0], env), _number(st.at.cell[1], env)
        if isinstance(x, X.Unset) or isinstance(y, X.Unset):
            return None
        # the first lane crosses the written edge; the rest follow clockwise from a plug and
        # counter-clockwise from a socket, so the first lanes of a plug and a socket meet
        dx, dy = C.side_step(SIDES[(SIDES.index(st.at.side) + 1) % 4])
        if st.role == "socket":
            dx, dy = -dx, -dy
        wide = 1 + idef.tracks
        from .elaborate import row
        return Face(st.name, st.role, idef.name, fid, st.at.side,
                    tuple((ln.name, ln.at, *((x + t * dx, y + t * dy) for t in
                                             (ln.at, ln.at + wide - 1))) for ln in idef.lanes),
                    _even(idef, ienv, el),
                    tuple((ln.name, ln.limit) for ln in idef.lanes if ln.limited), wide,
                    row(idef.name, fid[0], idef, ienv))
    return _quiet(el, look)


def of_module(el, mod, file, env) -> dict:
    out = {}
    for st in mod.body:
        if isinstance(st, S.Face):
            f = face_of(el, st, file, env)
            if f is not None:
                out[st.name] = f
    return out


def ports(el, st: S.Face, file, path, node, env):
    """M46: the ports of a face, ``FACE.LANE``, each written where the interface puts it."""
    where = f"{path}.{st.name}"
    got = interface(el, st, file, env)
    if got is None:
        have = sorted(el.source.scopes[file].interfaces)
        el.find("no-interface", where, f"{st.kind} is not an interface in this file", st.line, file,
                advice="this file has " + ", ".join(have) if have else
                f'write `interface {st.kind} {{ ... }}`, or import {st.kind} from "<file>.fk"')
        return
    idef, ienv, _fid = got
    known = {p.name for p in idef.params}
    for k, _v in st.args:
        if k not in known:
            el.find("no-param", where, f"interface {st.kind} has no parameter {k}", st.line, file)
    for k, v in ienv.items():
        if isinstance(v, X.Unset):
            el.unset(where, "interface parameter", k, v, st.line, file)
            return
    x = el.whole(st.at.cell[0], env, "cell", where, st.line, file)
    y = el.whole(st.at.cell[1], env, "cell", where, st.line, file)
    face = el.faces.get(path, {}).get(st.name)
    if x is None or y is None or face is None:
        return
    if idef.tracks:
        from . import rails
        rails.port(el, st, idef, face, file, path, node)                        # RL5
        return
    for ln, (_n, _t, (cx, cy), _last) in zip(idef.lanes, face.lanes):
        name, way, cell = f"{st.name}.{ln.name}", _way(ln.way, st.role), (int(cx), int(cy))
        if isinstance(ln.rate, tuple):                          # two halves, a rate each
            el.pairs[f"{path}.{name}"] = (f"{path}.{name}.l", f"{path}.{name}.r")
            written = [(f"{name}.{h.lower()}", (its,), h, r)
                       for h, its, r in zip("LR", ln.items, ln.rate)]
        else:
            written = [(name, ln.items, None, ln.rate)]
        for n, items, half, rate in written:
            el.port(S.Port(n, M.EDGE, way, items, S.PortAt(face.side, half, cell), rate,
                           line=st.line), file, path, node, ienv)
        for pp in (f"{path}.{st.name}.{ln.name}", *(f"{path}.{st.name}.{ln.name}.{s}" for s in "lr")):
            el.face_ports.add(pp)


# -- standing an instance by its faces (M47, M48) ------------------------------------------------------

class _Wait(Exception):
    """The instance named stands later in the file, or by this one."""


class _No(Exception):
    def __init__(self, msg, advice=""):
        super().__init__(msg)
        self.advice = advice


def _target(el, ref, path, node, pending):
    """(face in ``node``'s cells, inside) of a written reference."""
    if ref.port is None:
        f = el.faces.get(path, {}).get(str(ref)) if len(ref.parts) == 1 else None
        if f is None:
            raise _No(f"{ref} is no plug or socket of this module",
                      "write @INSTANCE.FACE, or @FACE for the module's own")
        return f, True
    if len(ref.parts) != 1:
        raise _No(f"{ref} reaches inside {ref.parts[0][0]} (M14)")
    name, idx = ref.parts[0]
    cpath = el.child_path(path, name)
    if idx is not None:
        from . import stack as stackmod
        if name in pending:
            raise _Wait(name)
        got, why = stackmod.cells_at(cpath, idx, el.stacks.get(cpath))
        if why or len(got) != 1:
            raise _No(why or f"{ref} names {len(got)} cells: an instance stands by one")
        cpath = got[0]
    elif name in pending:
        raise _Wait(name)
    if cpath not in el.instances:
        raise _No(f"there is no instance {name} here")
    f = el.faces.get(cpath, {}).get(ref.port)
    if f is None:
        have = ", ".join(sorted(el.faces.get(cpath, {}))) or "none"
        raise _No(f"{name} has no plug or socket {ref.port} (it has: {have})")
    own = el.root.find(f"{el.root.name}/{cpath}")
    lanes, side = [], f.side
    for n, t, *ends in f.lanes:
        got = [own.edge(int(x), int(y), f.side).in_(node).at(node) for x, y in ends]
        side = got[0][1]
        lanes.append((n, t, *(c for c, _s in got)))
    return replace(f, side=side, lanes=tuple(lanes)), False


def _choose(mine, target, inside, by, name, ref, but=None):
    """The face of the new instance that meets ``target``."""
    if by is not None:
        f = mine.get(by)
        if f is None:
            raise _No(f"{name} has no plug or socket {by} (it has: {', '.join(sorted(mine)) or 'none'})")
        if not f.meets(target, inside):
            raise _No(f"{by} is {f.words()} and {ref} is {target.words()}: they do not meet"
                      + ("" if f.id != target.id else "; a plug meets a socket")
                      + ("" if f.id == target.id or f.interface != target.interface
                         else f", for their {f.interface} is not the same one"))
        return f
    can = [f for n, f in mine.items() if n != but and f.meets(target, inside)]
    if len(can) != 1:
        alike = [f for f in mine.values() if f.interface == target.interface and f.id != target.id]
        if not can and alike:
            raise _No(f"{ref} is {target.words()}, and {name}'s {alike[0].interface} is not the same "
                      f"one: {_args(alike[0].id)} against {_args(target.id)}")
        what = ", ".join(f"{n} ({f.words()})" for n, f in sorted(mine.items())) or "no plug or socket"
        raise _No(f"{ref} is {target.words()}, and {len(can) or 'none'} of {name}'s faces can meet "
                  f"it: {what}", f"say which: @{ref} by {can[0].name}" if can else "")
    return can[0]


def _args(fid):
    return ", ".join(f"{k}={v}" for k, v in fid[2]) or f"the one in {fid[0]}"


def _meet(target, inside):
    """(cell, side) in the parent where a lane that meets ``target``'s lane stands."""
    if inside:
        return lambda c: c, target.side
    dx, dy = C.side_step(target.side)
    return (lambda c: (c[0] + dx, c[1] + dy)), SIDES[(SIDES.index(target.side) + 2) % 4]


def place(near, target, inside):
    """(x, y, quarter turns) of an instance whose face ``near`` meets ``target``."""
    to, side = _meet(target, inside)
    k = (SIDES.index(side) - SIDES.index(near.side)) % 4
    (x, y), (a, b) = to(near.partner(target, inside)[0][2]), _turn(k, *near.lanes[0][2])
    return x - a, y - b, k


def _miss(at, far, target, inside):
    """How far the face at the other end is from where it should be: (dx, dy), or None: it turns
    another way."""
    to, side = _meet(target, inside)
    x, y, k = at
    if (SIDES.index(far.side) + k) % 4 != SIDES.index(side):
        return None
    (a, b), (tx, ty) = _turn(k, *far.lanes[0][2]), to(far.partner(target, inside)[0][2])
    return x + a - tx, y + b - ty


def stand(el, st: S.Inst, scope, file, path, node, env, pending):
    """An instance written ``@s.o ...`` -> the same with its cell, its turn and its fitted sizes.
    Raises ``_Wait`` where it stands by an instance not elaborated yet. None: reported."""
    cpath = el.child_path(path, st.name)
    try:
        got = _stand(el, st, scope, file, path, cpath, node, env, pending)
        el.stood_by[cpath] = el.child_path(path, st.at.target.parts[0][0]) if st.at.target.port else path
        return got
    except _No as e:
        el.find("mate", cpath, str(e) + " (M47)" * ("(M" not in str(e)), st.line, file,
                advice=e.advice)
        return None


def _stand(el, st, scope, file, path, cpath, node, env, pending):
    at = st.at
    if st.kind.startswith("$"):
        word = env.get(st.kind[1:])
        if not isinstance(word, str):
            raise _No(f"{st.kind} names no module")
        base, mfile, mod, args = el.named_kind(word, st.args, scope)
    else:
        base, mfile, mod, args = el.resolve_kind(st.kind, st.args, scope)
    written = args
    base_ = base
    if base == "Stack":                                     # a Stack stands by a face of its first cell
        if at.to is not None:
            raise _No("a Stack stands by one face, of its first cell: it has no far end to fit",
                      f"write its n, and @{at.target} alone")
        cell = _quiet(el, lambda: el.value(args["cell"], env, cpath, st.line, file=file)) if "cell" in args else None
        base, mfile, mod, more = el.named_kind(cell, (), scope) if isinstance(cell, str) else (None, mfile, mod, {})
        args = {**more, **{k: v for k, v in args.items() if k not in ("cell", "n", "along")}}
    if base != "module":
        raise _No(f"{st.kind} is " + ("not a module here" if base is None else f"a {base}")
                  + ": only a module has plugs and sockets",
                  "" if base is None else "put it in a module that has them")
    target, inside = _target(el, at.target, path, node, pending)
    goal = _target(el, at.to, path, node, pending) if at.to is not None else None
    free = [p for p in taken(mod) if p not in args and not any(q.name == p and q.has_default for q in mod.params)]
    if len(free) > 1:
        raise _No(f"{mod.name} takes {len(free)} interfaces, and @{at.target} says one (M50)",
                  "write " + " and ".join(f"{p}=NAME" for p in free[1:]))
    taken_ = dict.fromkeys(free, target.row)                    # M50: the interface of the face it stands against
    args, written = {**args, **taken_}, {**written, **taken_}
    sizes = [k for k, v in args.items() if isinstance(v, S.Word) and v.text == FIT]
    vals = _quiet(el, lambda: {k: el.value(v, env, cpath, st.line, file=file)
                               for k, v in args.items() if k not in sizes})
    if sizes and goal is None:
        raise _No(f"{', '.join(sizes)}={FIT} has nothing to reach (M48)",
                  f"name the other end: @{at.target} to INSTANCE.FACE")
    unknown = [k for k in sizes if k not in {p.name for p in mod.params}]
    if unknown:
        raise _No(f"{mod.name} has no parameter {', '.join(unknown)}")

    def faces(z):
        got = of_module(el, mod, mfile, _quiet(el, lambda: _env(el, mod.params, {**vals, **z}, mfile)))
        return got
    one = {k: Fraction(1) for k in sizes}
    mine = faces(one)
    near = _choose(mine, target, inside, at.by, mod.name, at.target, at.to_by)
    if goal is None:
        x, y, k = place(near, target, inside)
        got = _placed(st, written, {}, x, y, k, free)
        if base_ == "Stack" and "along" not in written:      # a Stack grows away from the face it stands by
            from .stack import rail_mating
            far = [n for a, b, _step in rail_mating(mine) for n, m in ((a, b), (b, a)) if m == near.name]
            got = replace(got, args=(*got.args, *(("along", S.Word(n)) for n in far)))
        return got
    far = _choose(mine, goal[0], goal[1], at.to_by, mod.name, at.to, near.name)

    def miss(z):
        f = faces(z)
        p = place(f[near.name], target, inside)
        return _miss(p, f[far.name], *goal), p
    z = _solve(mod.name, sizes, one, miss, at) if sizes else {}
    got, p = miss(z)
    if got != (0, 0):
        if got is None:
            raise _No(f"{mod.name} from {at.target} does not turn the way {at.to} faces (M48)")
        raise _No(f"{mod.name} from {at.target} ends {_tiles(got)} away from {at.to}"
                  + (f" at {_sizes(z)}: a formula of its faces is no straight line in the size"
                     if sizes else "") + " (M48)", "" if sizes else f"write a size {FIT}")
    _in_order(el, mod, mfile, {**vals, **z}, z, at)
    for k, v in z.items():
        el.values.append(X.Value(f"{cpath} {k}", FIT, int(v), st.line))                # M12
    return _placed(st, args, z, *p, free)


def _solve(name, sizes, one, miss, at):
    """M48: the one set of whole sizes that brings the far face to its place."""
    e0 = miss(one)[0]
    if e0 is None:
        raise _No(f"{name} from {at.target} does not turn the way {at.to} faces (M48)")
    per = []
    for k in sizes:
        e = miss({**one, k: Fraction(2)})[0]
        per.append((e[0] - e0[0], e[1] - e0[1]))
        if per[-1] == (0, 0):
            raise _No(f"{k} does not move the far end of {name}, so no gap says what it is (M48)",
                      f"write {k} as a number")
    want = (-e0[0], -e0[1])
    if len(sizes) > 2 or (len(sizes) == 2 and per[0][0] * per[1][1] == per[0][1] * per[1][0]):
        raise _No(f"the gap does not settle {' and '.join(sizes)} of {name} one by one: more than one "
                  "answer fits, and the toolkit never picks (M11, M48)",
                  f"write {sizes[-1]} as a number and leave {sizes[0]}={FIT}")
    if len(sizes) == 1:
        (a, b), i = per[0], 0 if per[0][0] else 1
        t = [Fraction(want[i]) / per[0][i]]
        off = (want[0] - a * t[0], want[1] - b * t[0])
        if off != (0, 0):
            raise _No(f"no {sizes[0]} of {name} closes the gap from {at.target} to {at.to}: they are "
                      f"{_tiles(off)} out of line (M48)")
    else:
        (a, b), (c, d) = per
        det = Fraction(a * d - b * c)
        t = [(want[0] * d - want[1] * c) / det, (a * want[1] - b * want[0]) / det]
    z = {k: 1 + v for k, v in zip(sizes, t)}
    for k, v in z.items():
        if v.denominator != 1:
            raise _No(f"the gap from {at.target} to {at.to} asks {name} for {k}={float(v):g}, "
                      "which is no whole size (M48)")
        if v < 0:
            raise _No(f"the gap from {at.target} to {at.to} asks {name} for {k}={int(v)}: "
                      f"{at.to} is too near, or behind (M48)")
    return {k: Fraction(v) for k, v in z.items()}


def _in_order(el, mod, mfile, vals, z, at):
    """A size that turns the module's box inside out is no size."""
    if mod.area is None or mod.area.kind != "box" or not z:
        return
    env = _quiet(el, lambda: _env(el, mod.params, vals, mfile))
    (a, b), (c, d) = [[_number(e, env) for e in cell] for cell in mod.area.cells]
    if not any(isinstance(v, X.Unset) for v in (a, b, c, d)) and (c < a or d < b):
        raise _No(f"{_sizes(z)} leaves {mod.name} no room between {at.target} and {at.to} (M48)",
                  "faces that touch already need nothing between them" if c == a - 1 or d == b - 1
                  else "")


def _tiles(e):
    parts = [f"{abs(float(v)):g} {way}" for v, way in
             ((e[0], "across (x)"), (e[1], "down (y)")) if v]
    return " and ".join(parts) + " tiles"


def _sizes(z):
    return ", ".join(f"{k}={int(v)}" for k, v in z.items())


def _placed(st, args, z, x, y, k, more=()):
    num = lambda v: X.make(("num", Fraction(v)), st.line)          # noqa: E731
    new = tuple((n, num(z[n]) if n in z else v) for n, v in args.items() if n in dict(st.args) or n in z or n in more)
    return replace(st, at=S.Place(int(x), int(y), int(k)), args=new)


# -- the nets that follow (M49) ------------------------------------------------------------------------

def ref_face(el, ref, path):
    """The face a net's end names whole, ``i`` or ``s.o``: (its instance's path, name), or None."""
    if len(ref.parts) != 1 or ref.parts[0][1] is not None:
        return None
    name = ref.parts[0][0]
    if ref.port is None:
        return (path, name) if name in el.faces.get(path, {}) else None
    cpath = el.child_path(path, name)
    return (cpath, ref.port) if ref.port in el.faces.get(cpath, {}) else None


def bundle(el, st: S.Net, file, path, env) -> bool:
    """M49: ``net run: i -> o`` between whole faces is one net for each lane, by the lanes' names,
    each driven from the side its items come from. True where ``st`` is one."""
    ends = [c for c in (*st.drivers, *st.consumers)]
    got = [ref_face(el, c.ref, path) for c in ends]
    if not any(got):
        return False
    where = el.net_path(path, st.name)
    if not all(got) or any(c.rate or c.intermittent or c.duty for c in ends):
        el.find("face-net", where, "a net of whole faces has only faces at its ends, and no rate= "
                "(M49)", st.line, file, advice="name the lanes: FACE.LANE")
        return True
    faces = [el.faces[p][n] for p, n in got]
    if any(f.wide > 1 for f in faces):
        el.find("face-net", where, "a rail port is on a train net, not on a net of items (RL6)", st.line,
                file, advice=f"track {st.name}: " + ", ".join(str(c.ref) for c in ends))
        return True
    if len({f.id for f in faces}) != 1:
        el.find("face-net", where, "the faces of this net are of different interfaces: "
                + ", ".join(f"{c.ref} is {f.words()}" for c, f in zip(ends, faces)) + " (M49)",
                st.line, file)
        return True
    for ln, *_at in faces[0].lanes:
        for half in ("", ".l", ".r"):
            drv, con = [], []
            for c, (p, n) in zip(ends, got):
                port = el.ports.get(f"{p}.{n}.{ln}{half}")
                if port is None:
                    continue
                ref = S.Ref(((n, None),), f"{ln}{half}", c.ref.line) if p == path else \
                    S.Ref(c.ref.parts, f"{n}.{ln}{half}", c.ref.line)
                (drv if (port.way == "in") == (p == path) else con).append(replace(c, ref=ref))
            if not drv and not con:
                continue
            name = f"{st.name}-{ln}{half.replace('.', '-')}"
            if not drv or not con:
                el.find("face-net", where, f"lane {ln} has no {'source' if not drv else 'end'}: "
                        "every face of the net crosses it the same way (M49)", st.line, file,
                        advice="a run through a module goes from a socket to a plug")
                break
            words = {} if st.limited else faces[0].limited(ln)
            el.net(replace(st, name=name, drivers=tuple(drv), consumers=tuple(con), **words),
                   file, path, env)
    return True


def _canon(xy, side):
    (x, y) = xy
    return {"n": (x, y - 1, "s"), "w": (x - 1, y, "e")}.get(side, (x, y, side))


def join(el, file, path, node, env, line=0):
    """M49: where two faces of this module's instances stand on one edge, or an instance's on the
    module's own, their lanes are joined, a net each. Faces that touch and do not meet are reported."""
    here = [(path, None)] + [(p, i) for p, i in el.instances.items() if p in el.faces and (
        (i.parent or "") == path or (i.parent in el.stacks
                                     and (el.instances[i.parent].parent or "") == path))]
    at, faces = {}, {}
    for p, inst in here:
        own = node if inst is None else el.root.find(f"{el.root.name}/{p}")
        for n, f in el.faces.get(p, {}).items():
            faces[p, n] = f
            for ln, _t, *ends in f.lanes:
                for x, y in dict.fromkeys(ends):
                    (cell, side) = own.edge(int(x), int(y), f.side).in_(node).at(node)
                    at.setdefault(_canon(cell, side), []).append((p, n, ln))
    pairs = {}
    for on in at.values():
        for i, a in enumerate(on):
            for b in on[i + 1:]:
                if a[:2] != b[:2]:
                    pairs.setdefault((a[:2], b[:2]), []).append((a[2], b[2]))
    taken = {c.port for net in el.nets.values() if net.scope == path for c in net.connections}
    for (a, b), lanes in pairs.items():
        fa, fb = faces[a], faces[b]
        inside = path in (a[0], b[0]) and a[0] != b[0]
        ia, ib = el.instances.get(a[0]), el.instances.get(b[0])
        if ia is not None and ib is not None and ia.parent == ib.parent and ia.parent in el.stacks:
            continue                                    # the Stack has joined its own cells (M21)
        say = [_short(p, path) + n for p, n in (a, b)]
        ln = (ib or ia).line if ib or ia else line
        meets = fa.meets(fb, inside) and len(lanes) == len(fa.lanes) * fa.wide and \
            {x: y for x, y in lanes} == {x[0]: y[0] for x, y in zip(fa.lanes, fa.partner(fb, inside))}
        if not meets:
            if not {pp for p, n in (a, b) for pp in taken if pp.startswith(f"{p}.{n}.")}:
                why = (f"{len(lanes)} of {max(len(fa.lanes), len(fb.lanes))} lanes touch"
                       if fa.meets(fb, inside) and fa.wide == 1 else "they stand out of line"
                       if fa.meets(fb, inside) else f"{say[0]} is {fa.words()}, {say[1]} {fb.words()}")
                el.find("face-touch", el.net_path(path, say[1]), f"{say[0]} and {say[1]} touch and do "
                        f"not meet: {why} (M49)", ln, file)
            continue
        if fa.wide > 1:
            from . import rails
            rails.meet(el, path, a, b, _plain(say[0]), ln, file)                # RL7
            continue
        for x, y in lanes:
            for half in ("", ".l", ".r"):
                pa, pb = (el.ports.get(f"{p}.{n}.{w}{half}") for (p, n), w in ((a, x), (b, y)))
                if pa is None or pb is None or pa.path in taken or pb.path in taken:
                    continue
                refs = []
                for (p, n), w, port in ((a, x, pa), (b, y, pb)):
                    if p == path:
                        refs.append((port.way == "in", S.Ref(((n, None),), f"{w}{half}", ln)))
                    else:
                        refs.append((port.way == "out",
                                     S.Ref(((_short(p, path)[:-1], None),), f"{n}.{w}{half}", ln)))
                drv, con = [r for d, r in refs if d], [r for d, r in refs if not d]
                if len(drv) != 1:
                    continue
                name = _plain(f"{say[0]}-{x}{half}")
                if el.net_path(path, name) in el.nets:
                    name += "-" + _plain(say[1])
                el.net(S.Net(name, (S.Conn(drv[0]),), (S.Conn(con[0]),), line=ln, **fa.limited(x)),
                       file, path, env)


def _plain(name):
    return name.replace(".", "-").replace("/", "-")


def _short(p, path):
    """An instance's name in its parent, with the dot before a face; "" for the parent itself."""
    return "" if p == path else (p[len(path) + 1:] if path else p) + "."
