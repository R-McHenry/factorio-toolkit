"""The ``elaborate`` step: source and parameter values -> the design (B8; M3-M30; R1, R3, R4).

What it does, in order:

1. **Parameters** (M8-M12): the top file's parameters take the script's values, then each
   instance's module takes its arguments. Every expression is evaluated per instance. A
   parameter with no default and no value is reported by name, with every expression that
   depends on it, and what depends on it is left out of the design; nothing is picked (M11).
   Every parameter and expression is reported with its value (M12, ``Design.values``).
2. **Instances** (M5-M7, G8-G10): kinds are resolved (a ``kind`` line fills parameters), each
   instance gets its path (M3), its node (G21) and its area (M13, G25). A ``Stack`` is expanded
   with ``fk.design.stack`` (M21), a ``Literal`` read by ``fk.design.literal`` (M27). An
   instance's kind may be a parameter's word (M37), read as a kind in the file the word is
   written in, as a Stack's ``cell=`` is.
3. **Ports** (M16-M20): each module's ports become ``Port`` values in the instance's node. A
   port that stands on a machine takes its items and its ask from the Literal's entity (M20,
   A2). A port written at an entity's fluid box (``@m.fluid2``, M39) takes its edge from the
   game's data for the entity's place and turn, and its fluid from the recipe.
4. **Nets** (M23-M25, M14): each net's connections are resolved to port paths. A reference that
   reaches past a port into a module is reported with the line to write (M14, M4). Nets that
   meet at a port are joined (``Net.joined``).
5. **Power** (M19, M26): ``fk.design.power`` gives each power port its net id.
6. **Circuits** (Y1-Y8): signals are claimed (``fk.circuits.signals``), wires resolved to
   connectors (``fk.circuits.wires``), settings put on the Literal's entities (M28, R4); a
   ``modules`` setting is written as the game's ``items`` requests (M38).
7. **Seeds and words** (S4, S5): ``seed`` lines become ``Design.seeds``; ``unroute`` and
   ``hold`` are recorded on the design.
8. **Free data** (M30) is gathered by path and given no meaning.

A design problem is a finding (B16). Only source that cannot be read raises (J6).
"""
from __future__ import annotations

import os
import re
from fractions import Fraction

from ..geom import Node, Transform
from ..geom.frame import Frame
from ..lang import syntax as S
from ..lang import expr as X
from ..report import Finding, Frozen
from . import faces as facemod
from . import rails as railmod
from . import model as M
from . import stack as stackmod

__all__ = ["elaborate"]

_PARAM = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)")
_PER = {"s": 1, "min": 60, "h": 3600}


def _num(v):
    """A Fraction as the plain number it is."""
    if isinstance(v, Fraction):
        return int(v) if v.denominator == 1 else float(v)
    return v


class _Named(str):
    """A word as written, with the file it was written in (``file``). Where it names a kind (an
    instance's ``$param`` kind, M37; a Stack's ``cell=``, M21) it is read as a kind in that file
    first. It is a plain ``str`` in every other use; an Instance keeps it as a plain ``str``."""


class Row(_Named):
    """A word that names an interface (M50): ``vals`` holds its parameters' values where they came with a face, and
    ``tiles`` is what it takes of an edge. As plain text it is ``Name`` or ``Name<param=value>``."""

    vals = None
    tiles = 0


def row(name, file, idef, vals=None):
    """The ``Row`` of an interface of ``file``."""
    text = name + ("<" + ", ".join(f"{k}={v}" for k, v in vals.items()) + ">" if vals else "")
    r = Row(text)
    r.file, r.vals, r.tiles, r.name = file, dict(vals or {}), idef.lanes[-1].at + 1 + idef.tracks, name
    return r


def _plain(v):
    return str(v) if isinstance(v, _Named) else v


def _ranges(ks) -> str:
    """Cell numbers as runs: [0, 1, 2, 5] -> ``0..2,5`` (M22)."""
    out, start = [], None
    for i, k in enumerate(ks):
        if start is None:
            start = k
        if i + 1 == len(ks) or ks[i + 1] != k + 1:
            out.append(str(start) if start == k else f"{start}..{k}")
            start = None
    return ",".join(out)


class _Elab:
    """One elaboration: what the passes gather."""

    def __init__(self, source, catalog):
        self.source = source
        self.cat = catalog
        self.root = None
        self.instances = {}
        self.ports = {}
        self.nets = {}
        self.literal_wires = []
        self.entities = {}              # key -> Entity, in the root node
        self.insts = {}                 # path -> InstRec
        self.names = {}                 # module instance path -> {entity name: key}
        self.power_lines = []           # (scope path, syntax.PowerNet)
        self.signal_lines = []          # (scope path, syntax.Signal)
        self.wire_lines = []            # (scope path, syntax.Wire)
        self.set_lines = []             # (scope path, syntax.Set, env)
        self.seeds = []
        self.unroute = []
        self.values = []
        self.findings = []
        self.data = {}                  # path -> mapping
        self.stacks = {}                # stack path -> n
        self.blank = set()              # ports written with no items
        self.ways = []                  # (port, role, net scope, line, file): G15, checked last
        self.idle_boxes = {}            # port path -> why: a fluid box its recipe leaves unused (M39)
        self.named_by = {}              # instance path -> (param, module): its kind by parameter (M37)
        self.faces = {}                 # module instance path -> {face name: faces.Face} (M46)
        self.face_ports = set()         # the ports a plug or a socket made (M46)
        self.rail_ports = {}            # path -> model.RailPort (RL5)
        self.tracks = []                # model.Track, a line each (RL6)
        self.odd_ports = set()          # the rail ports said to be off their module's grid (RL2)
        self.stood_by = {}              # an instance placed by a face -> the instance whose face it is (M47)
        self.pairs = {}                 # pair port path -> (its left lane's port, its right's) (G14)

    # -- findings and values -----------------------------------------------------------------

    def find(self, code, where, msg, line=0, file="", advice="", warning=False):
        self.findings.append(Finding(code, where, msg, line=line or None, file=file,
                                     step="elaborate", advice=advice, warning=warning))

    def value(self, v, env, where="", line=0, file=None):
        """A written value under ``env``: an Expr, a Rate, a word or text with ``$name`` in it, a
        nest of those. Returns the plain value, or ``X.Unset``. A bare word given ``file`` (where
        it was written) comes back as a ``_Named``, so it can be read as a kind there (M37)."""
        if isinstance(v, _Named):                       # a value already
            return v
        if isinstance(v, S.Expr):
            if v.tree[0] == "param":                    # a bare $name: any kind of value
                got = env.get(v.tree[1], X.Unset((v.tree[1],)))
            else:
                got = X.evaluate(v, X.numbers(env))
            got = _num(got)
            if X.params_of(v) and where:
                self.values.append(X.Value(where, v.text, got, line or v.line))     # M12
            return got
        if isinstance(v, S.Word):
            return v.text if file is None else self._named(v.text, file)
        if isinstance(v, S.Repeat):                     # only inside a list (M38): see below
            return X.Unset(())
        if isinstance(v, S.Raw):
            return self.value(v.value, env)
        if isinstance(v, S.Data):
            got = self.value(dict(v.items), env)
            return {} if isinstance(got, X.Unset) else got
        if isinstance(v, S.Rate):
            got = self.value(v.expr, env, where, line)
            return got if isinstance(got, X.Unset) else float(got) / _PER[v.per]
        if isinstance(v, str):
            missing = [n for n in _PARAM.findall(v) if isinstance(env.get(n, X.Unset(())), X.Unset)]
            if missing:
                return X.Unset(tuple(missing))
            whole = _PARAM.fullmatch(v)
            if whole:
                return env[whole.group(1)]
            return _PARAM.sub(lambda m: str(env[m.group(1)]), v)
        if isinstance(v, (list, tuple)):
            out = []
            for x in v:
                if isinstance(x, S.Repeat):             # M38: NAME * N is N copies of NAME
                    n = self.repeat_count(x, env, where, line)
                    if isinstance(n, X.Unset):
                        out.append(n)
                    else:
                        out.extend([x.word.text] * n)
                else:
                    out.append(self.value(x, env))
            bad = [p for x in out if isinstance(x, X.Unset) for p in x.params]
            return X.Unset(tuple(bad)) if bad else type(v)(out)
        if isinstance(v, dict):
            out = {k: self.value(x, env) for k, x in v.items()}
            bad = [p for x in out.values() if isinstance(x, X.Unset) for p in x.params]
            return X.Unset(tuple(bad)) if bad else out
        return v

    def _named(self, text, file):
        scope = self.source.scopes.get(file)
        if scope is not None and text in scope.interfaces:
            return row(text, *scope.interfaces[text])           # M50
        w = _Named(text)
        w.file = file
        return w

    def repeat_count(self, rep, env, where, line):
        """The count of ``NAME * N`` in a list (M38): a whole number of 0 or more, or Unset."""
        try:
            got = X.whole(rep.count, X.numbers(env),
                          f"the count of {rep}")
        except ValueError as err:                       # M10: never rounded
            self.find("fraction", where or rep.word.text, str(err), line)
            return X.Unset(())
        if isinstance(got, X.Unset):
            return got
        if got < 0:
            self.find("repeat", where or rep.word.text, f"{rep}: a count is 0 or more", line)
            return X.Unset(())
        if X.params_of(rep.count) and where:
            self.values.append(X.Value(f"{where} count", rep.count.text, got, line))   # M12
        return got

    def whole(self, e, env, what, where, line, file):
        """A whole number where one is expected (M10, G23): an int, or None with a finding."""
        if not isinstance(e, S.Expr):
            return e
        try:
            got = X.whole(e, X.numbers(env), what)
        except ValueError as err:
            self.find("fraction", where, str(err), line, file)
            return None
        if X.params_of(e):
            self.values.append(X.Value(f"{where} {what}", e.text, got, line))        # M12
        if isinstance(got, X.Unset):
            self.unset(where, what, e.text, got, line, file)
            return None
        return got

    def unset(self, where, what, text, got, line, file):
        """M11: a value that depends on a parameter with no value is reported, never picked."""
        if not got.params:              # already reported where it was found (a bad count, M38)
            return
        self.find("unset-param", where, f"{what} {text} depends on "
                  f"{', '.join('$' + p for p in got.params)}, which has no value", line, file,
                  advice="give it a default, an argument, or a value from the make script")

    # -- modules -----------------------------------------------------------------------------

    def module(self, mod: S.Module, file: str, path: str, node: Node, env: dict):
        """Elaborate one module body at ``path`` ("" is the top level)."""
        scope = self.source.scopes[file]
        if mod.data is not None:
            # M30: the module's data and the instance's are both handed over at the path; where
            # both give a key the instance's value is kept (NOTES). Instance.data stays its own.
            mine = self.data.get(path) or {}
            self.data[path] = {**dict(self.value(mod.data, env) or {}), **dict(mine)}
        body = list(mod.body)
        mine = facemod.of_module(self, mod, file, env)          # M46: where its own faces stand
        if mine:
            self.faces[path] = mine
        self.stand(body, scope, file, path, node, env)          # pass 2: instances
        for st in body:                                         # pass 3: ports
            if isinstance(st, S.Port):
                self.port(st, file, path, node, env)
            elif isinstance(st, S.Face):
                facemod.ports(self, st, file, path, node, env)  # M46
        for st in body:                                         # pass 4 and the rest
            if isinstance(st, S.Net):
                if not facemod.bundle(self, st, file, path, env):               # M49
                    self.net(st, file, path, env)
            elif isinstance(st, S.Track):
                railmod.track(self, st, file, path)             # RL6
            elif isinstance(st, S.PowerNet):
                self.power_lines.append((path, st))
            elif isinstance(st, S.Signal):
                self.signal_lines.append((path, st))
            elif isinstance(st, S.Wire):
                self.wire_lines.append((path, st))
            elif isinstance(st, S.Set):
                self.set_lines.append((path, st, env))
            elif isinstance(st, S.Seed):
                self.seeds.append((path, st))
            elif isinstance(st, S.Unroute):
                self.unroute.append(self.net_path(path, st.net))
        facemod.join(self, file, path, node, env)               # M49

    def stand(self, body, scope, file, path, node, env):
        """Every instance of a body, in the order written; one that stands by another's face
        (M47) after that other, wherever in the file it is written."""
        left = [st for st in body if isinstance(st, S.Inst)]
        while left:
            pending, later = {st.name for st in left}, []
            for st in left:
                pending.discard(st.name)
                if isinstance(st.at, S.Mate):
                    try:
                        st = facemod.stand(self, st, scope, file, path, node, env,
                                           pending | {st.name} | {x.name for x in later})
                    except facemod._Wait:
                        later.append(st)
                        continue
                    if st is None:
                        continue
                self.instance(st, scope, file, path, node, env)
            if len(later) == len(left):
                names = ", ".join(st.name for st in later)
                self.find("mate", self.child_path(path, later[0].name), f"{names}: each stands by "
                          "another of these, so none has a place (M47)", later[0].line, file,
                          advice=f"give one a cell: {later[0].name} = {later[0].kind}<...> @(x, y)")
                return
            left = later

    @staticmethod
    def child_path(path, name):
        return f"{path}/{name}" if path else name

    @staticmethod
    def net_path(path, name):
        return f"{path}/{name}" if path else name

    def resolve_kind(self, kind, args, scope, origin=None):
        """Follow ``kind`` lines to a core kind or a module (M7): the instance's own arguments
        override the kind's. Returns ("Stack" | "Literal" | "module", file, module, args).
        ``origin``, a dict, is filled with the file each argument was written in (M37)."""
        merged = dict(args)
        if origin is not None:
            origin.update({k: scope.file for k in merged})
        seen = set()
        file = scope.file
        while True:
            if kind in S.CORE_KINDS:
                return kind, file, None, merged
            if kind in scope.modules:
                mfile, mod = scope.modules[kind]
                return "module", mfile, mod, merged
            if kind in scope.kinds and kind not in seen:
                seen.add(kind)
                kfile, kd = scope.kinds[kind]
                for k, v in kd.args:
                    if k not in merged and origin is not None:
                        origin[k] = kfile
                    merged.setdefault(k, v)
                kind, scope, file = kd.kind, self.source.scopes[kfile], kfile
                continue
            return None, file, None, merged

    def named_kind(self, word, args, scope, origin=None):
        """A kind named by a word value (M37, M21): read in the file the word was written in,
        then in ``scope``'s file. Returns what :meth:`resolve_kind` returns."""
        scopes = []
        f = getattr(word, "file", None)
        if f in self.source.scopes:
            scopes.append(self.source.scopes[f])
        if scope not in scopes:
            scopes.append(scope)
        got = None
        for sc in scopes:
            o = {} if origin is not None else None
            got = self.resolve_kind(str(word), args, sc, o)
            if got[0] is not None:
                if origin is not None:
                    origin.update(o)
                    origin.update({k: scope.file for k in args})
                return got
        return got

    def instance(self, st: S.Inst, scope, file, path, node, env):
        cpath = self.child_path(path, st.name)
        x = self.whole(st.at.x, env, "x", cpath, st.line, file)
        y = self.whole(st.at.y, env, "y", cpath, st.line, file)
        rot = 0 if st.at.rot is None else self.whole(st.at.rot, env, "rot", cpath, st.line, file)
        if x is None or y is None or rot is None:
            return                                              # M11: left out
        origin = {}
        via = None
        if st.kind.startswith("$"):                             # M37: a kind by parameter
            pname = st.kind[1:]
            word = env.get(pname, X.Unset((pname,)))
            if isinstance(word, X.Unset):
                self.values.append(X.Value(f"{cpath} kind", st.kind, word, st.line))   # M12
                self.unset(cpath, "kind", st.kind, word, st.line, file)
                return
            self.values.append(X.Value(f"{cpath} kind", st.kind, _plain(word), st.line))
            if not isinstance(word, str):
                self.find("no-kind", cpath, f"{st.kind} is {word!r}, not the name of a module, a "
                          "kind, a Stack or a Literal", st.line, file,
                          advice=f"give ${pname} a module's name: <{pname}=ModuleName>")
                return
            via = (pname, str(word))
            base, kfile, mod, args = self.named_kind(word, st.args, scope, origin)
        else:
            base, kfile, mod, args = self.resolve_kind(st.kind, st.args, scope, origin)
        if base is None:
            what = st.kind if via is None else f"{st.kind} is {via[1]}, which"
            where_ = "in this file" if via is None or getattr(word, "file", file) == file else \
                f"in {os.path.basename(word.file)} (where the word is written) or in this file"
            self.find("no-kind", cpath, f"{what} is not a module, a kind, a Stack or a Literal "
                      f"{where_}", st.line, file,
                      advice=f'import {via[1] if via else st.kind} from "<file>.fk"; the library '
                      "has machines.fk, rows.fk, bus.fk and switch.fk; the core has Stack and "
                      "Literal only")                                                  # M6
            return
        if st.data is not None:
            self.data[cpath] = self.value(st.data, env)
        vals = {}
        for k, v in args.items():
            got = self.value(v, env, f"{cpath} {k}", st.line, file=origin.get(k, file))
            if isinstance(got, X.Unset):
                self.unset(cpath, k, getattr(v, "text", str(v)), got, st.line, file)
            vals[k] = got
        child = node.child(st.name, x, y, rot)
        at = Transform(x, y, rot)
        if base == "Literal":
            self.literal(st, cpath, path, child, at, vals, file)
        elif base == "Stack":
            self.stack(st, cpath, path, child, at, vals, self.source.scopes[kfile], kfile)
        else:
            if via is not None:
                self.named_by[cpath] = via
            self.module_instance(st.name, mod, kfile, cpath, path, child, at, vals, st.line)

    def module_instance(self, name, mod, mfile, cpath, parent, child, at, vals, line):
        env = {}
        for p in mod.params:                                    # M8
            if p.name in vals:
                env[p.name] = vals[p.name]
            elif p.has_default:
                env[p.name] = self.value(p.default, env, f"{cpath} {p.name}", p.line, file=mfile)
            else:
                env[p.name] = X.Unset((p.name,))
                self.find("unset-param", cpath, f"parameter {p.name} of {mod.name} has no default "
                          "and no value", line, mfile,
                          advice=f"{name} = {mod.name}<{p.name}=...>")              # M11
            self.values.append(X.Value(f"{cpath} ${p.name}", "", _plain(env[p.name]), line))     # M12
        declared = {p.name for p in mod.params}
        via = self.named_by.get(cpath)
        for k in vals:
            if k not in declared:
                named = f" (the module ${via[0]} names)" if via else ""         # M37
                self.find("no-param", cpath, f"{mod.name}{named} has no parameter {k}", line, mfile,
                          advice=f"{mod.name}'s parameters: "
                          + (", ".join(p.name for p in mod.params) or "none") if via else "")
        if not facemod.named(self, mod, env, cpath, line, mfile):                  # M50
            return
        area = self.area(mod.area, env, child, cpath, mfile)
        self.instances[cpath] = M.Instance(
            cpath, M.MODULE, mod.name, tuple(sorted((k, _plain(v)) for k, v in env.items()
                                                    if not isinstance(v, X.Unset))),
            parent or None, at, area, line, mfile,
            data=Frozen(self.data.get(cpath, {})), buffer=bool(mod.buffer))          # M32
        self.module(mod, mfile, cpath, child, env)
        if not any(p.kind == M.POWER and p.instance == cpath for p in self.ports.values()):
            pp = f"{cpath}.power"                              # M19: one, written or not
            self.ports[pp] = M.Port(pp, M.POWER, cpath, "power", line=line)

    def area(self, area, env, node, where, file):
        """A written area as a value in the instance's node (G25, M13)."""
        if area is None:
            return None
        cells = []
        for ex, ey in area.cells:
            cx = self.whole(ex, env, "area", where, area.line, file)
            cy = self.whole(ey, env, "area", where, area.line, file)
            if cx is None or cy is None:
                return None
            cells.append((cx, cy))
        if area.kind == "box":
            (ax, ay), (bx, by) = cells
            if bx < ax or by < ay:
                self.find("area", where, f"box ({ax},{ay}) ({bx},{by}): the first cell comes "
                          "first (G3)", area.line, file,
                          advice=f"box ({min(ax, bx)},{min(ay, by)}) ({max(ax, bx)},{max(ay, by)})")
                ax, bx, ay, by = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
            return node.box(ax, ay, bx, by)
        try:
            return node.cells(Frame.from_polygon(cells).tiles())                 # G4
        except ValueError as err:
            self.find("area", where, str(err), area.line, file)
            return None

    def literal(self, st, cpath, parent, child, at, vals, file):
        from . import literal as litmod
        name = vals.get("file")
        if not isinstance(name, str):
            self.find("literal", cpath, "a Literal takes file=", st.line, file,
                      advice=f'{st.name} = Literal<file="..."> @(x, y)')
            return
        lpath = os.path.join(os.path.dirname(file), name)
        if not os.path.exists(lpath):
            lib = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "library", name)
            lpath = lib if os.path.exists(lib) else lpath
        params = {k: v for k, v in vals.items() if k != "file"}
        links = []
        rows, found = litmod.read(lpath, params, child, self.cat, wires=links)
        from ..layout.record import WireRec
        self.literal_wires.extend(WireRec(w.net, w.colour, f"{cpath}/{w.a}", f"{cpath}/{w.b}")
                                  for w in links)
        self.findings.extend(found)
        self.instances[cpath] = M.Instance(
            cpath, M.LITERAL, name, tuple(sorted(((k, _plain(v)) for k, v in params.items()),
                                                 key=lambda kv: kv[0])),
            parent or None, at, None, st.line, file,
            data=Frozen(self.data.get(cpath, {})))
        names = self.names.setdefault(parent, {})
        from ..layout.record import Entity
        for label, e in rows:
            local = e.key
            key = f"{cpath}/{local}"
            self.entities[key] = Entity(key, e.name, e.piece.in_(self.root), e.attrs)
            names[f"{st.name}.{local}"] = key
            if label:
                names.setdefault(label, key)
            if len(rows) == 1:
                names.setdefault(st.name, key)

    def stack(self, st, cpath, parent, child, at, vals, scope, file):
        cell = vals.get("cell")
        n = vals.get("n")
        if isinstance(n, X.Unset) or isinstance(cell, X.Unset):
            return
        base, mfile, mod, kargs = self.named_kind(cell, (), scope)          # M21, M37
        if base != "module" or not isinstance(n, int) or isinstance(n, bool) or n < 0:
            self.find("stack", cpath, "a Stack takes cell=<a module> and n=<a count>",
                      st.line, file, advice=f"{st.name} = Stack<cell=Module, n=4> @(x, y)")
            return
        cell_vals = {k: v for k, v in vals.items() if k not in ("cell", "n", "along")}
        along = vals.get("along")
        for k, v in kargs.items():
            cell_vals.setdefault(k, self.value(v, {}))
        self.instances[cpath] = M.Instance(
            cpath, M.STACK, mod.name, (("n", n),), parent or None, at, None, st.line, file,
            data=Frozen(self.data.get(cpath, {})))
        self.stacks[cpath] = n
        if n == 0:                      # a Stack of none: it stands, and holds nothing (M21)
            return
        # cell 0 first: the step to the next cell follows from its mating ports (M21)
        c0 = child.child("0", 0, 0, 0)
        self.module_instance("0", mod, mfile, f"{cpath}/0", cpath, c0, Transform(), cell_vals,
                             st.line)
        ports0 = [p for p in self.ports.values() if p.instance == f"{cpath}/0"]
        pairs, found = stackmod.mating(ports0, c0)
        rails = stackmod.rail_mating(self.faces.get(f"{cpath}/0", {}))
        if rails:
            found = []
        step, forward, found2 = stackmod.step_of(pairs, c0, along if isinstance(along, str) else None, rails)
        if n == 1:                      # one cell needs no step, so no mating either
            return
        for msg in found + found2:
            self.find("stack", cpath, msg, st.line, file)
        if step is None:
            return
        dx, dy = step
        for k in range(1, n):
            ck = child.child(str(k), k * dx, k * dy, 0)
            self.module_instance(str(k), mod, mfile, f"{cpath}/{k}", cpath, ck,
                                 Transform(k * dx, k * dy, 0), cell_vals, st.line)
        for i, (a, b, s) in enumerate(rails):                   # RL7: one of its own for each pair of rail ports
            for k in range(n - 1):
                one, two = (k, k + 1) if s == (dx, dy) else (k + 1, k)
                railmod.meet(self, cpath, (f"{cpath}/{one}", a), (f"{cpath}/{two}", b), f"meet{i}.{k}", st.line, file)
        for i, (out, inn) in enumerate(pairs):                  # one net for each mated pair
            for k in range(n - 1):
                # forward: cell k's out meets cell k+1's in; backward: cell k+1's out, cell k's in
                a = f"{cpath}/{k if forward[i] else k + 1}.{out.name}"
                b = f"{cpath}/{k + 1 if forward[i] else k}.{inn.name}"
                items = tuple(i for lane in out.items for i in lane)
                np = f"{cpath}/mate{i}.{k}"
                self.nets[np] = M.Net(np, cpath, (M.Connection(a, M.DRIVER, items, line=st.line),
                                                  M.Connection(b, M.CONSUMER, items, line=st.line)),
                                      fluid=out.fluid, joined=np, line=st.line)

    # -- ports -------------------------------------------------------------------------------

    def port(self, st: S.Port, file, path, node, env):
        pp = f"{path}.{st.name}"
        where = pp
        items = tuple(tuple(self.value(i, env) for i in lane) for lane in st.items)
        if any(isinstance(i, X.Unset) for lane in items for i in lane):
            self.find("unset-param", where, "the port's items depend on a parameter with no "
                      "value", st.line, file)
            return
        if st.kind == M.EDGE and len(items) == 2:
            # G14, M16: an edge of two lanes is two ports, a lane each. Two names name them in
            # lane order, the first the left looking along the flow; one name is a pair port
            # whose lanes are the ports NAME.l and NAME.r. Each is a port like any other
            names = st.names or (f"{st.name}.l", f"{st.name}.r")
            if not st.names:
                self.pairs[pp] = tuple(f"{path}.{n}" for n in names)
            if st.rate is not None:
                self.find("lane-rate", where, "a port of two lanes is two ports (G14): its "
                          "rate= says neither lane's ask", st.line, file,
                          advice="write each lane as a port of its own, `@(x, y, sL)` and "
                          "`@(x, y, sR)`, each with its rate=")
            for n, ln, its in zip(names, ("L", "R"), st.items):
                self.port(S.Port(n, st.kind, st.way, (its,), S.PortAt(
                    st.at.side, ln, st.at.cell), None, data=st.data, line=st.line), file,
                    path, node, env)
            return
        if not any(items) and not (st.at is not None and st.at.fluid is not None):
            self.blank.add(pp)
        rate = None
        if st.rate is not None:
            rate = self.value(st.rate, env, f"{where} rate", st.line)
            if isinstance(rate, X.Unset):
                self.unset(where, "rate", st.rate.expr.text, rate, st.line, file)
                rate = None
        kw = dict(instance=path, name=st.name, way=st.way, items=items, line=st.line,
                  rate=rate, rate_written=rate is not None,
                  data=Frozen(self.value(st.data, env) if st.data else {}))
        if st.kind in (M.WIRE, M.POWER):
            key = self.names.get(path, {}).get(st.entity)
            if key is None:
                self.find("no-entity", where, f"{st.entity} names no entity of this module's "
                          "Literal", st.line, file)
                return
            self.ports[pp] = M.Port(pp, st.kind, entity=key, connector=st.connector, **kw)
            return
        at = st.at
        if st.kind == M.EDGE and at.fluid is not None:          # M39: at an entity's fluid box
            got = self.fluid_box(st, path, node, file, where, items)
            if got is None:
                return
            edge, side, items = got
            kw["items"] = items
            port = M.Port(pp, M.EDGE, edge=edge, side=side, lane=None, **kw)
        elif st.kind == M.EDGE:
            edge = None
            if at.cell is not None:
                cx = self.whole(at.cell[0], env, "port cell", where, st.line, file)
                cy = self.whole(at.cell[1], env, "port cell", where, st.line, file)
                if cx is None or cy is None:
                    return
                edge = node.edge(cx, cy, at.side)               # G13
            port = M.Port(pp, M.EDGE, edge=edge, side=at.side, lane=at.lane, **kw)
        else:
            # M17: any one or more cells, written as cells and boxes of cells
            cells = []
            for part in at.cells or ():
                got = []
                for ex, ey in (part if S.is_box(part) else (part,)):
                    cx = self.whole(ex, env, "port cell", where, st.line, file)
                    cy = self.whole(ey, env, "port cell", where, st.line, file)
                    if cx is None or cy is None:
                        return
                    got.append((cx, cy))
                (ax, ay), (bx, by) = got[0], got[-1]
                cells += [(x, y) for y in range(min(ay, by), max(ay, by) + 1)
                          for x in range(min(ax, bx), max(ax, bx) + 1)]
            port = M.Port(pp, M.CELL, cells=node.cells(dict.fromkeys(cells)), **kw)
        at = self.__dict__.setdefault("_port_at", {})     # {port path: (file, line) written}
        first = at.setdefault(pp, (str(file), st.line))
        if first != (str(file), st.line):
            # M16 (card 0038, pass 64): a port's name is written once in its module; a second
            # writing of it is an error naming both places (the place written last stands)
            # TEST: M16 tests/test_router_p57_cut_every_port.py a port written twice is an error
            #       naming both lines
            seen = self.__dict__.setdefault("_twice", set())
            if (str(file), st.line, st.name) not in seen:
                seen.add((str(file), st.line, st.name))
                one = first[0] == str(file)
                self.find("port-twice", where, f"port {st.name} is written twice in its module: "
                          f"first at line {first[1]}" + ("" if one else f" of {first[0]}")
                          + f", again at line {st.line}" + ("" if one else f" of {file}")
                          + "; a port's "
                          "name is written once, and a second place needs a name of its own (M16)",
                          st.line, file)
        self.ports[pp] = port

    def fluid_box(self, st, path, node, file, where, items):
        """``@ENTITY.fluidN`` (M39) -> (the edge, its side, the items): the pipe connection of the entity's
        fluid box N, as the game numbers its boxes, read from the game's data for the entity's
        cell and turn in the module, so it turns with the module like any edge (G9). With no
        items written, the port carries the fluid the entity's recipe puts in the box (M20). A box
        with more than one connection, or none, or an entity with no such box, is a finding that
        gives the edges to write (M4). None when there is no edge."""
        ent, n = st.at.fluid
        key = self.names.get(path, {}).get(ent)
        if key is None:
            self.find("no-entity", where, f"{ent} names no entity of this module's Literal",
                      st.line, file)
            return None
        e = self.entities[key]
        piece = e.piece.in_(node)                               # G21: in the module's cells
        cell, d = piece.xy(node), piece.dir(node)
        try:
            conns = self.cat.box_connections(e.name, n, cell, d)
        except KeyError:
            boxes = self.cat.fluid_boxes(e.name)
            have = ", ".join(f"fluid{b['index']} ({b.get('production')})" for b in boxes)
            self.find("fluid-box", where, f"{e.name} has no fluid box {n}"
                      + (f": its boxes are {have}" if have else ": it has no fluid boxes"),
                      st.line, file, advice=f"port {st.name}: {st.way} @{ent}.fluid1"
                      if boxes else f"port {st.name}: {st.way} ITEMS @(x, y, side)")
            return None
        if len(conns) != 1:
            lines = "   or   ".join(f"@({t[0]}, {t[1]}, {sd})" for t, sd in conns)
            self.find("fluid-box", where, f"fluid box {n} of {e.name} has {len(conns)} pipe "
                      "connections: a port is one edge (M16), so name it by its edge", st.line,
                      file, advice=lines or f"port {st.name}: {st.way} ITEMS @(x, y, side)")
            return None
        (tx, ty), side = conns[0]
        if not any(items):
            fluid = self.cat.box_fluid(e.name, n, e.attr("recipe"), e.attr("resource"))
            if fluid is None:
                self.idle_boxes[f"{path}.{st.name}"] = (
                    f"fluid box {n} of {e.name} holds no fluid"
                    + (f" for {e.attr('recipe')}" if e.attr("recipe") else ""))
            else:
                items = ((fluid,),)
        return node.edge(tx, ty, side), side, items

    def modules_request(self, key, got, line, both=False):
        """``set ENTITY: modules = [NAME, ...]`` (M38) -> the game's ``items`` field: one request
        for each module (by name and quality, in the order they first come), each slot of the
        list a stack of the entity's module inventory, in order. None, with a finding, when the
        list cannot be written: a name that is no module, more modules than the entity has slots,
        an entity with no module inventory, ``items`` set on it as well."""
        from ..facts import facts as factmod, quality as qmod
        e = self.entities[key]
        names = [got] if isinstance(got, str) else list(got) if isinstance(got, (list, tuple)) \
            else None
        if names is None or not all(isinstance(n, str) for n in names):
            self.find("modules", key, f"modules is a list of module names, got {got!r}", line,
                      advice="set m: modules = [productivity-module-2 * 4]")
            return None
        if both:
            self.find("modules", key, "modules writes the entity's items: set one or the "
                      "other (M38)", line, advice="set m: modules = [...]   (and no items)")
            return None
        known = factmod.load().get("modules") or {}
        bad = [n for n in names if qmod.split(n)[0] not in known]
        if bad:
            self.find("modules", key, f"{', '.join(dict.fromkeys(bad))} "
                      f"{'is no module' if len(set(bad)) == 1 else 'are no modules'}", line,
                      advice="set m: modules = [speed-module-2 * 2]")
            return None
        inv = self.cat.module_inventory(e.name) if names else 0
        slots = int((factmod.load()["entities"].get(qmod.split(e.name)[0]) or {})
                    .get("module_slots") or 0)
        if names and (inv is None or not slots):
            self.find("modules", key, f"{e.name} has no module slots", line)
            return None
        if len(names) > slots:
            self.find("modules", key, f"{len(names)} modules for {e.name}'s {slots} slots", line,
                      advice=f"at most {slots}: [{qmod.split(names[0])[0]} * {slots}]")
            return None
        return self.cat.module_requests(e.name, names)   # the one writer of module requests

    def on_machines(self, layout):
        """A port that stands on a machine takes its items and its ask from it (M20, A2). Run
        once every entity stands, since beacons anywhere in the design count. Nets then take
        their items and whether they are fluid from their ports."""
        import dataclasses
        from . import literal as litmod
        from ..asks import nominal
        for pp, port in list(self.ports.items()):
            if port.kind not in (M.EDGE, M.CELL):
                continue
            path = port.instance
            mine = {k: e for k, e in self.entities.items()
                    if not path or k.startswith(path + "/")}
            key = litmod.machine_of(mine, port, self.root, self.cat)
            items, rate = port.items, port.rate
            if key is not None:
                rates = nominal.machine_sides(layout, self.entities[key], self.cat)[port.way != "in"]
                if not items and pp not in self.idle_boxes:
                    items = (tuple(sorted(i for i, r in rates.items() if r > 0))
                             # a burner on mixed fuel takes its fuels as written (N12, N13)
                             + (nominal.fuel_items(self.entities[key], self.cat)
                                if port.way == "in" else ()),)
                if rate is None:
                    flat = list(dict.fromkeys(i for lane in items for i in lane))
                    rate = sum(rates.get(i, 0.0) for i in flat) if flat else None
            flat = [i.split("@")[0] for lane in items for i in lane]
            fluid = bool(flat) and all(self.cat.is_fluid(i) for i in flat)
            self.ports[pp] = dataclasses.replace(port, items=items, rate=rate, machine=key,
                                                 fluid=fluid)
        for np, net in list(self.nets.items()):
            conns = tuple(dataclasses.replace(
                c, items=tuple(dict.fromkeys(i for lane in self.ports[c.port].items for i in lane)))
                for c in net.connections)
            fluid = bool(conns) and all(self.ports[c.port].fluid for c in conns)
            mixed = {self.ports[c.port].fluid for c in conns}
            if len(mixed) > 1:                                  # N5
                self.find("fluid-and-items", np, "the net joins fluid ports and item ports",
                          net.line)
            self.nets[np] = dataclasses.replace(net, connections=conns, fluid=fluid)

    # -- nets --------------------------------------------------------------------------------

    def ref_ports(self, ref: S.Ref, path, line, file):
        """A written reference -> the port paths it names (M3, M22). A reference that reaches
        past a port into a module is reported (M14)."""
        parts = list(ref.parts)
        if ref.port is not None and len(parts) == 1 and parts[0][1] is None \
                and f"{path}.{parts[0][0]}.{ref.port}" in self.pairs \
                and self.child_path(path, parts[0][0]) not in self.instances:
            self.pair_whole(f"{path}.{parts[0][0]}.{ref.port}", str(ref), line, file)
            return []
        if ref.port is not None and len(parts) == 1 and parts[0][1] is None \
                and f"{path}.{parts[0][0]}.{ref.port}" in self.ports \
                and self.child_path(path, parts[0][0]) not in self.instances:
            return [f"{path}.{parts[0][0]}.{ref.port}"]        # a lane of its own (G14, M46)
        if ref.port is None and len(parts) == 1 and parts[0][1] is None \
                and f"{path}.{parts[0][0]}" in self.ports:
            return [f"{path}.{parts[0][0]}"]                   # the module's own port, from inside
        if ref.port is None and len(parts) == 1 and parts[0][1] is None \
                and f"{path}.{parts[0][0]}" in self.pairs:
            self.pair_whole(f"{path}.{parts[0][0]}", str(ref), line, file)
            return []
        if ref.port is None:
            self.find("no-port", self.net_path(path, str(parts[-1][0])), "a connection is a port "
                      "(N1, M23)", line, file, advice="name the port: instance.port")
            return []
        bases = [path]
        depth = 0
        for name, idx in parts:
            nxt = []
            for b in bases:
                p = self.child_path(b, name)
                if idx is None:
                    nxt.append(p)
                else:
                    cells, why = stackmod.cells_at(p, idx, self.stacks.get(p))
                    nxt.extend(cells)
                    if why:
                        self.find("index", p, why, line, file)
            bases = nxt
            depth += 1
        if depth > 1:                                           # M14
            first = self.child_path(path, parts[0][0])
            inst = self.instances.get(first)
            if inst is not None and inst.kind == M.MODULE:
                self.find("past-port", first, f"the reference reaches inside {first}: nothing "
                          "outside a module reaches inside it except through a port (M14)",
                          line, file, advice=f"give {inst.of} a port and connect {parts[0][0]}.<port>")
                return []
        out = []
        for b in bases:
            pp = f"{b}.{ref.port}"
            if pp in self.ports:
                out.append(pp)
            elif pp in self.pairs:
                self.pair_whole(pp, str(ref), line, file)
            elif pp in self.rail_ports:
                self.find("rail-net", pp, "a rail port is on a train net, not on a net of items "
                          "(RL6)", line, file, advice=f"track NAME: {ref}")
            elif b in self.named_by:                            # M37: say which module it is
                pname, mname = self.named_by[b]
                have = sorted(p.name for p in self.ports.values()
                              if p.instance == b and p.kind in (M.EDGE, M.CELL))
                self.find("no-port", pp, f"{mname}, the module ${pname} names here, has no port "
                          f"{ref.port}", line, file,
                          advice=f"its ports: {', '.join(have) or 'none'}; or give ${pname} a "
                          f"module with a port {ref.port}")
            else:
                self.find("no-port", pp, "no such port", line, file)
        return out

    def pair_whole(self, pp, written, line, file):
        """G14, M16: a net names a pair port by one of its lanes; named whole it is an error."""
        left, right = self.pairs[pp]
        self.find("pair-lane", pp, f"{written} is a pair port of two lanes: a net names one "
                  f"of them, {written}.l (the left) or {written}.r (the right) (G14, M16)",
                  line, file, advice=f"name a lane, {written}.l or {written}.r, or give the "
                  "port two names: `port a, b: in LEFT | RIGHT @...`")

    def net(self, st: S.Net, file, path, env):
        np = self.net_path(path, st.name)
        conns = []
        for role, side in ((M.DRIVER, st.drivers), (M.CONSUMER, st.consumers)):
            for c in side:
                rate = None if c.rate is None else self.value(c.rate, env, f"{np} rate", st.line)
                if isinstance(rate, X.Unset):
                    self.unset(np, "rate", c.rate.expr.text, rate, st.line, file)
                    continue
                duty = None if c.duty is None else self.value(c.duty, env, f"{np} duty", st.line)
                if isinstance(duty, X.Unset):
                    duty = None
                for pp in self.ref_ports(c.ref, path, st.line, file):
                    port = self.ports[pp]
                    if port.kind not in (M.EDGE, M.CELL):
                        self.find("port-kind", pp, f"a {port.kind} port is not a connection of a "
                                  "net", st.line, file)
                        continue
                    if pp in self.idle_boxes:                   # M39
                        self.find("fluid-box", pp, f"{self.idle_boxes[pp]}: write the fluid on "
                                  "the port, or leave it out of every net", st.line, file)
                    self.ways.append((pp, role, path, st.line, file))
                    conns.append(M.Connection(pp, role, tuple(i for lane in port.items for i in lane),
                                              rate, c.intermittent,
                                              None if duty is None else float(duty), st.line))
        fluid = bool(conns) and all(self.ports[c.port].fluid for c in conns)
        self.nets[np] = M.Net(np, path, tuple(conns), st.reach, st.hold, st.limited, fluid, np,
                              line=st.line,
                              data=Frozen(self.value(st.data, env) if st.data else {}),
                              limit=st.limit)

    def join(self):
        """Nets that meet at a port are one net for the judge (J7): ``Net.joined``."""
        import dataclasses
        tops = join_nets(self.nets, self.ports, self.instances)
        for n in list(self.nets):
            self.nets[n] = dataclasses.replace(self.nets[n], joined=tops[n])

    def is_buffer(self, path) -> bool:
        inst = self.instances.get(path) if path else None
        return bool(inst is not None and inst.buffer)

    def directions(self):
        """G15: a port's own word against the role it is written in. Seen from inside its
        module, a boundary port turns round (its ``in`` drives the nets inside); a port that
        stands on a machine of the module's own Literal does not: it is the machine's."""
        for pp, role, scope, line, file in self.ways:
            port = self.ports[pp]
            inside = port.instance == scope and port.machine is None
            want = ("in" if role == M.DRIVER else "out") if inside else \
                   ("out" if role == M.DRIVER else "in")
            if port.way and port.way != want:
                self.find("direction", pp, f"{pp} is an {port.way} port, written here as "
                          f"a {role}", line, file, warning=True)

    def narrow(self):
        """What a connection carries on its net (N1). A port written with no items takes them
        from its machine (M20) or, standing on none, from the net: within each joined net the
        drivers say what travels, and a blank port's connection carries that. A machine's blank
        port carries only the part of its items that travels on this net."""
        import dataclasses
        groups = {}
        for np, net in self.nets.items():
            groups.setdefault(net.joined, []).append(np)
        from ..facts import sets as setmod
        cat = self.cat

        def plain(items):
            return [i for i in items if not setmod.is_set(i)]
        for members in groups.values():
            conns = [c for np in members for c in self.nets[np].connections]
            # what travels: the drivers' items, a driver's set name standing for the items the
            # other connections name that it includes (N12, N13)
            known = {i for c in conns if c.role == M.DRIVER for i in plain(c.items)}
            dsets = [i for c in conns if c.role == M.DRIVER for i in c.items if setmod.is_set(i)]
            if dsets:
                known |= {i for c in conns if c.role != M.DRIVER for i in plain(c.items)
                          if setmod.covers_any(dsets, i, cat)}
            if not known:
                known = {i for c in conns for i in plain(c.items)}
            if not known:
                continue
            for np in members:
                net, new = self.nets[np], []
                for c in net.connections:
                    if c.port in self.blank:
                        if c.items and any(setmod.is_set(i) for i in c.items):
                            keep = tuple(i for i in plain(c.items) if i in known) + tuple(
                                i for i in sorted(known) if i not in c.items
                                and setmod.covers_any([x for x in c.items if setmod.is_set(x)],
                                                      i, cat))
                        else:
                            keep = tuple(i for i in c.items if i in known) if c.items else ()
                        c = dataclasses.replace(c, items=keep or tuple(sorted(known)))
                    elif any(setmod.is_set(i) for i in c.items):
                        # a set name written on a port: the items of the net it includes (N13)
                        sets_ = [i for i in c.items if setmod.is_set(i)]
                        mine = plain(c.items)
                        c = dataclasses.replace(c, items=tuple(mine) + tuple(
                            i for i in sorted(known) if i not in mine
                            and setmod.covers_any(sets_, i, cat)))
                    elif c.role != M.DRIVER and self.ports[c.port].kind == M.CELL \
                            and set(c.items) & known and set(c.items) - known:
                        # M17, N1: a cells port is no lane; each net that ends there takes what
                        # that net carries of the port's items (two one-lane nets into one
                        # machine's `fa: in a, b` are a net of a and a net of b)
                        c = dataclasses.replace(c, items=tuple(i for i in c.items if i in known))
                    new.append(c)
                fluid = all(self.cat.is_fluid(i.split("@")[0]) for c in new for i in c.items) \
                    and any(c.items for c in new)
                self.nets[np] = dataclasses.replace(net, connections=tuple(new), fluid=fluid)

    def sushi(self):
        """Sushi nets (N7-N9, N13). A joined net is sushi when it has more than one item: its
        connections' items, as ``narrow`` left them, read from the net alone, whatever carries
        it (a belt's two lanes are two ports, so two nets on one belt are two nets, G14). Then:

        - N8: a sushi net carries ``limited "TEXT"``: without the word it is a finding that its
          it will fill; with the word and no text it is an error (NOT confirmed by the owner:
          NOTES.md), the word stays optional, and its text too, on a net that is not sushi;
        - N9: the end of its belt is read on the flat design (the owner, 2026-12-13: "that
          should be something determined by flattened topology when inserters pull from a belt
          end into a machine"): it is where hands take from the belt's last cell into a machine
          or chest, and that holder must be a buffer's (M32) taking every item of the net. The
          routed belt is judged so (``fk.judge.ends.sushi_ends``). Here, before routing: a
          consumer on a module's edge port is not an end (the belt goes on into the module, the
          player's, to its real end); a buffer port that does not take every item names the
          items it leaves; and where every consumer is a hand off the belt (a cell port) and none
          is a buffer taking every item, the belt must end at a hand into something that is not
          one, a finding naming the items with nowhere to go. A mid-belt consumer need not be a
          buffer (confirmed by the owner).
        """
        import dataclasses
        from ..facts import sets as setmod
        groups = {}
        for np, net in self.nets.items():
            groups.setdefault(net.joined, []).append(np)
        for name, members in sorted(groups.items()):
            nets = [self.nets[np] for np in members]
            if any(n.fluid for n in nets):
                continue
            uses = {}
            for n in nets:
                for c in n.connections:
                    uses[c.port] = uses.get(c.port, 0) + 1
            items = sorted({i for n in nets for c in n.connections for i in c.items
                            if not setmod.is_set(i)
                            and not self.cat.is_fluid(i.split("@")[0])})
            # TEST: N7 a net of one item on each of a belt's two lanes is two nets, neither sushi
            if len(items) < 2:
                continue
            for np in members:
                self.nets[np] = dataclasses.replace(self.nets[np], sushi=True)
            head = min(nets, key=lambda n: (n.path.count("/"), n.path))
            line = head.line
            limited = [n for n in nets if n.limited]
            if not limited:                                                     # N8
                self.find("unlimited", name, f"sushi net of {', '.join(items)} without "
                          "`limited`: nothing says what limits what goes onto it, so it "
                          "fills", line, advice=f'net {head.path.rsplit("/", 1)[-1]} limited '
                          '"what limits it": ...')
            elif all(n.limit is None for n in limited):
                self.find("limited-text", name, "a sushi net's `limited` says what limits "
                          "what goes onto it", line,
                          advice=f'net {head.path.rsplit("/", 1)[-1]} limited "TEXT": ...')
            ends, good, taken, onward, last = [], [], set(), False, False       # N9
            for n in nets:
                for c in n.connections:
                    if c.role != M.CONSUMER or uses[c.port] > 1:
                        continue
                    last = True
                    port = self.ports[c.port]
                    buf = self.is_buffer(port.instance) and n.scope != port.instance
                    written = [i for lane in port.items for i in lane]
                    short = setmod.takes_all(written, items, self.cat) if written else ()
                    if buf:
                        taken |= set(items) - set(short)
                    if buf and not short:
                        good.append(c.port)
                    elif buf and port.kind == M.EDGE:
                        ends.append((c.port, short, buf, n.line))
                    elif port.kind == M.EDGE:
                        onward = True       # the belt goes on into the module: not an end
            for pp, nowhere, buf, ln in ends:
                what = "a buffer that does not take"
                self.find("sushi-end", pp, f"an end of sushi net {name} is {what} "
                          f"{', '.join(nowhere)} {'have' if len(nowhere) > 1 else 'has'} "
                          "nowhere to go", ln,
                          advice="end the belt at a buffer's port that takes every item: "
                          "`port fill: in all @w` in a `module NAME buffer`")
            if last and not good and not onward:        # a road closed on itself has no end and needs none (N11)
                nowhere = [i for i in items if i not in taken] or items
                self.find("sushi-end", name, f"no end of sushi net {name} is a port of a "
                          f"buffer taking every item: {', '.join(nowhere)} "
                          f"{'have' if len(nowhere) > 1 else 'has'} nowhere to go", line,
                          advice="end the belt at a buffer's port that takes every item: "
                          "`port fill: in all @w` in a `module NAME buffer`")

    def buffers(self):
        """M33: a buffer has a wire port that reads what it holds; one without is an error."""
        for path, inst in sorted(self.instances.items()):
            if inst.buffer and not any(p.kind == M.WIRE and p.instance == path
                                       for p in self.ports.values()):
                self.find("buffer-wire", path, f"buffer {inst.of} has no wire port: a buffer "
                          "has one that reads what it holds (M33)", inst.line, inst.file,
                          advice="port read: wire ENTITY.CONNECTOR   (on the chest that holds)")

    def unmated(self):
        """M22: a Stack cell's port that neither mates nor is named by a net is a warning."""
        # TEST: M22 a cell's open port named only by the cell's own inner net is a warning
        def used(pp, cell):
            # a net written inside the cell itself does not tie the port to anything outside it
            return any(c.port == pp for net in self.nets.values()
                       if not (net.scope == cell or net.scope.startswith(cell + "/"))
                       for c in net.connections)
        # one finding for each Stack and port name, with the count of its cells and their range
        for sp in sorted(self.stacks):
            open_ = {}
            for pp, port in self.ports.items():
                if port.instance.startswith(sp + "/") and port.instance.count("/") == sp.count("/") + 1 \
                        and port.kind in (M.EDGE, M.CELL) and not used(pp, port.instance):
                    open_.setdefault(port.name, []).append((int(port.instance.rsplit("/", 1)[1]),
                                                            port.line))
            for name, cells in sorted(open_.items()):
                ks = sorted(k for k, _ in cells)
                text = _ranges(ks)
                n = self.stacks[sp]
                self.find("unmated", f"{sp}[{text}].{name}",
                          f"port {name} of {len(ks)} of the {n} cells ({text}) neither mates nor "
                          "is named by a net", cells[0][1], warning=True)

        # TEST: M49 tests/test_library_belts.py a face that meets nothing is named once, with its lanes
        for path, faces in sorted(self.faces.items()):
            inst = self.instances.get(path)
            if inst is None or inst.parent in self.stacks:
                continue
            for f in faces.values():
                lanes = [ln[0] for ln in f.lanes if f.wide == 1 and not any(
                    used(f"{path}.{f.name}.{ln[0]}{half}", path) for half in ("", ".l", ".r"))]
                if lanes:
                    what = f"{path}.{f.name} meets nothing" if len(lanes) == len(f.lanes) else \
                        f"{', '.join(lanes)} of {path}.{f.name} join nothing"
                    self.find("open-face", f"{path}.{f.name}", f"{what} and no net names "
                              + ("them" if len(lanes) > 1 else "it") + ": what comes there stops (M49)", inst.line, inst.file,
                              advice="stand a module against it, or name its lanes in a net", warning=True)


    def off_edge(self, top_area=None):
        """M16 (pass 44, the owner): a module that states an area is reached from outside only
        across its boundary (M14 blocks the outside to its inside part): an edge port whose
        edge is not on that boundary is a finding naming the module kind, the port and its cell
        and side, one for each kind and port. A module with no stated area (a merge) and a cells
        port are exempt; so is an unpinned port (its edge is chosen on the area's side)."""
        # TEST: M16 tests/test_design_p44_port_edge.py a port inside a module's box is a finding;
        #       one on its boundary, one of a module with no area and a cells port are not
        from ..geom import cells as C
        seen = set()
        for pp, port in sorted(self.ports.items()):
            if port.kind != M.EDGE or port.edge is None:
                continue
            if port.instance:
                inst = self.instances.get(port.instance)
                area, kind = (inst.area, inst.of) if inst is not None else (None, "")
            else:
                area, kind = top_area, self.root.name
            if area is None:
                continue
            try:
                a = area.in_(self.root)
                cells = set(C.box_cells(a.tuple(self.root))) if hasattr(a, "tuple") \
                    else set(a.cells(self.root))
                (x, y), side = port.edge.in_(self.root).at(self.root)
            except Exception:                       # noqa: BLE001 - an edge in no node of the tree
                continue
            dx, dy = C.side_step(side)
            if (x, y) in cells and (x + dx, y + dy) not in cells:
                continue
            if (kind, port.name) in seen:
                continue
            seen.add((kind, port.name))
            try:
                own = port.edge.in_(self.root.find(f"{self.root.name}/{port.instance}")
                                    if port.instance else self.root)
                (lx, ly), lside = own.at(own.node)
            except Exception:                       # noqa: BLE001
                (lx, ly), lside = (x, y), side
            self.find("port-off-edge", f"{kind}.{port.name}",
                      f"the edge port {port.name} of {kind} is the {lside} edge of its cell "
                      f"{lx},{ly}, which is not on the boundary of the module's stated area: it "
                      "cannot be reached from outside the module (M14, M16)", port.line,
                      warning=pp not in self.face_ports,        # M46: then it is no such face
                      advice="put the port on the edge of the module's box")


def join_nets(nets, ports, instances) -> dict:
    """{net path: the path of the net it is joined into} (J7): nets that meet at an edge port
    are one net, named by the outermost (fewest ``/``, then by name). A cell port is an end where
    a hand meets the thing on the cells: two nets that end there (ore by one belt, coal by
    another, into one furnace) stay two nets, each with its own hands (N1, M17); a buffer's port
    cuts the flow (M32, M34, N11). Elaboration joins the written nets with it; ``add_net`` and
    ``add_connection`` join again with what they add (B12: a net added by a script is the net
    written in source)."""
    # TEST: B12 J7 a net added at a port an inner net uses joins it and names it, as in source
    parent = {n: n for n in nets}

    def top(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    by_port = {}
    for n, net in nets.items():
        for c in net.connections:
            by_port.setdefault(c.port, []).append(n)
    for pp, group in by_port.items():
        port = ports.get(pp)
        if port is not None and port.kind == M.CELL:
            continue
        inst = instances.get(port.instance) if port is not None and port.instance else None
        if inst is not None and inst.buffer:
            continue
        for other in group[1:]:
            a, b = top(group[0]), top(other)
            if a != b:                                      # the outermost net names the whole
                keep, drop = sorted((a, b), key=lambda n: (n.count("/"), n))
                parent[drop] = keep
    return {n: top(n) for n in nets}


def elaborate(source, params: dict | None = None, *, catalog=None,
              module: str | None = None) -> M.Design:
    """Source -> ``Design``.

    ``source`` is a path to a ``.fk`` file or a ``fk.design.source.Source``. ``params`` gives
    values to the top file's parameters (M8, M11); the ratio calculator may have filled them
    (K24). ``catalog`` is the game's data (default: the supported game's).

    ``module`` (B9, pass 44): the name of a module kind the top file can name (its own, or one
    it imports, or a ``kind`` line naming one); the design is then that module alone, its body
    the top level in the module's own frame, its stated area the design's box, its edge ports the
    design's ports, ``params`` its parameters (as an instance would give them, M8). A make
    script routes a module alone this way and places the result at each copy.
    """
    # TEST: B9 tests/test_router_p44_hierarchy.py a module elaborated alone has its ports, nets
    #       and box in its own frame, its parameters given
    # TEST: R1 the design holds what was declared and no cell, piece or inserter the player did not write
    # TEST: R3 nothing procedural is accepted in source
    # TEST: R4 a setting written on the player's own entity is on that entity in Design.layout
    # TEST: M5 M7 an instance's parameters override its kind's
    # TEST: M6 no kind but a module, a Stack or a Literal elaborates
    # TEST: M13 a module's box cells may be expressions
    # TEST: M14 a ref that reaches past a port is refused; holds with and without a stated area
    # TEST: M16 M17 edge and cell ports resolve to the module's own cells
    # TEST: M20 a port on a machine carries the ask of the machine's recipe, modules and beacons
    # TEST: M23 every connection of a net is a port, by path
    # TEST: M28 a set's value may be a parameter or an expression
    # TEST: M30 data reaches the script with the thing's path and changes no other field
    # TEST: G26 elaborating at turns 0-3 gives designs that are exact rotations
    # TEST: N7 a net of `gear, plate` is sushi; two nets on the two lanes of one belt are not
    # TEST: N8 a sushi net without `limited` is a finding naming the net that says it fills
    # TEST: N9 a sushi belt ending at a plain chest names the items with nowhere to go; one
    #       ending at a buffer port `in all` is clean; an edge-port consumer is not an end
    # TEST: M32 nets on the two sides of a buffer's port are not joined
    # TEST: M33 a buffer without a wire port is an error finding
    from ..facts.catalog import Catalog
    from ..layout.record import Layout, InstRec
    from ..circuits import signals as sigmod, wires as wiremod, settings as setmod
    from . import power as powermod
    from . import source as srcmod
    src = source if isinstance(source, srcmod.Source) else srcmod.load(source)
    cat = catalog or Catalog.load()
    el = _Elab(src, cat)
    top = src.files[src.top].top or S.Module(os.path.basename(src.top))
    name = os.path.splitext(os.path.basename(src.top))[0]
    topfile = src.top
    if module is not None:
        from ..report import Misuse
        base, mfile, mod, _args = el.resolve_kind(module, {}, src.scopes[src.top])
        if base != "module" or mod is None:
            raise Misuse(f"elaborate: {module!r} is not a module the file {src.top} can name",
                         advice="name a module kind the file defines or imports")
        top, topfile, name = mod, mfile, mod.name
    el.root = Node(name)
    given = dict(params or {})
    env = {}
    for p in top.params:                                        # M8, M11
        if p.name in given:
            env[p.name] = facemod.given(el, given.pop(p.name), topfile) if any(
                p.name == q for q in facemod.taken(top)) else given.pop(p.name)
        elif p.has_default:
            env[p.name] = el.value(p.default, env, f"${p.name}", p.line,
                                   file=topfile)
        else:
            env[p.name] = X.Unset((p.name,))
            el.find("unset-param", f"${p.name}", "the parameter has no default and the compile "
                    "script gave no value", p.line, topfile,
                    advice=f'elaborate(source, params={{"{p.name}": ...}})')
        el.values.append(X.Value(f"${p.name}", "", _plain(env[p.name]), p.line))            # M12
    for k in given:
        el.find("no-param", f"${k}", "the file declares no such parameter", 0, topfile)
    if module is None and src.files[src.top].data is not None:
        el.data[""] = el.value(src.files[src.top].data, env)
    area = el.area(top.area, env, el.root, name, topfile)
    el.module(top, topfile, "", el.root, env)
    if ".power" not in el.ports:
        el.ports[".power"] = M.Port(".power", M.POWER, "", "power")               # M19
    el.on_machines(Layout(name=name, node=el.root, entities=dict(el.entities)))
    el.directions()
    el.join()
    el.narrow()
    el.sushi()
    el.buffers()
    el.unmated()
    el.off_edge(area)
    railmod.finish(el, area)                                    # RL2, RL5, RL7, RL8

    # power (M19, M26)
    power_nets, power, found = powermod.assign(el.instances, el.ports, el.power_lines)
    el.findings.extend(found)

    # circuits (Y1-Y8) and settings (M28, R4)
    auth = sigmod.Authority(sigmod.default_pool(cat))
    for scope, s in el.signal_lines:
        if s.pinned:
            auth.pin(s.name, s.pinned, s.line)
        else:
            auth.declare(s.name, s.line)
    sigmap = auth.assign()
    el.findings.extend(auth.findings)
    signals = {n: M.Signal(n, g, pinned=n in auth.pinned) for n, g in sigmap.items()}
    wires, found = wiremod.resolve(el.wire_lines, el.instances, el.ports, el.names,
                                   entities=el.entities, catalog=cat)
    el.findings.extend(found)
    settings = []
    for scope, st, senv in el.set_lines:
        ref = st.entity
        label = ".".join([p[0] for p in ref.parts] + ([ref.port] if ref.port else []))
        key = el.names.get(scope, {}).get(label)
        if key is None:
            el.find("no-entity", f"{scope}:{label}", "set names no entity of this module's "
                    "Literal", st.line)
            continue
        changes = {}
        for fld, val in st.fields:
            got = el.value(setmod.fill(val, sigmap), senv, f"{key} {fld}", st.line)
            if isinstance(got, X.Unset):
                el.unset(key, fld, str(val), got, st.line, "")
                continue
            if fld == "modules":                                # M38: the game's item requests
                both = "items" in changes or el.entities[key].attr("items") is not None \
                    or any(f == "items" for f, _v in st.fields)
                got = el.modules_request(key, got, st.line, both)
                if got is None:
                    continue
                fld = "items"
            changes[fld] = setmod.text_of(got)
            settings.append(M.Setting(key, fld, got, st.line))
        el.entities[key] = el.entities[key].with_attrs(**changes)             # R4

    # seeds (S4)
    from ..layout.text import parse_entity_line
    seeds = []
    for scope, st in el.seeds:
        node = el.root if not scope else el.root.find(f"{el.root.name}/{scope}")
        try:
            _, e = parse_entity_line(st.entity, node)
        except ValueError as err:
            el.find("seed", el.net_path(scope, st.net), str(err), st.line)
            continue
        seeds.append(M.Seed(el.net_path(scope, st.net), e.name, e.piece.in_(el.root), e.attrs,
                            st.line))
    from .edit import seed_checks
    el.findings.extend(seed_checks(seeds, el.root, cat))                      # S4, J3

    insts = {}
    for path, inst in el.instances.items():
        # the root's own name first: an instance named like the file is a child, not the root
        t = el.root.find(f"{el.root.name}/{path}").to_world()
        a = inst.area
        if a is not None:
            a = a.tuple(a.node) if hasattr(a, "tuple") else tuple(sorted(a.cells(a.node)))
        insts[path] = InstRec(path, inst.kind, t.x, t.y, t.rot, a)
    from ..layout.text import sort_wires
    layout = Layout(name=name, node=el.root, entities=dict(el.entities), insts=insts,
                    wires=sort_wires(el.literal_wires),
                    nets=tuple(sorted(el.nets)), area=area)               # I1: the design's box
    lines = [f"{name}: {len(el.instances)} instances, {len(el.ports)} ports, {len(el.nets)} nets, "
             f"{len(el.entities)} entities"]
    lines += [f"  {v.where} {v.text} = {v.value}" for v in el.values]                # M12
    lines += [f"  signal {n} = {g}" for n, g in sorted(sigmap.items())]             # Y2
    lines += [f.text() for f in el.findings]
    return M.Design(
        name=name, root=el.root, instances=Frozen(el.instances),
        ports=Frozen(el.ports), nets=Frozen(el.nets),
        power_nets=tuple(power_nets), power=Frozen(power),
        signals=Frozen(signals), wires=Frozen(wires),
        settings=tuple(settings), seeds=tuple(seeds), unroute=tuple(el.unroute), layout=layout,
        values=tuple(el.values), files=src.shas, area=area,
        data=Frozen({k: Frozen(v) for k, v in el.data.items()}),
        rail_ports=Frozen(el.rail_ports), tracks=tuple(el.tracks),
        findings=tuple(el.findings), lines=tuple(lines))
