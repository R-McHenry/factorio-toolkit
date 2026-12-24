"""The parser: ``.fk`` text -> ``syntax.File`` (M1-M5, M7, M13, M16-M19, M21-M28, M30, Y1, Y3).

A line the parser refuses says the line to write instead (M4): every :class:`FkSyntaxError`
carries ``advice``. The words of older forms are refused that way: a ``size WxH`` (write the
``box``), a core machine, row or bus kind (import it from the library, M6, M29), ``lanes``,
``width`` and ``lane`` on a net (asked in the make script, H3, P2), a ``cover`` or ``copper``
line (covers are compile steps, M31; a power net is ``power``, M26), ``when`` on a net or an
instance (a wire is written, Y5), ``n=auto`` (the toolkit never picks a value, M11).

The grammar is in :mod:`fk.lang.syntax`. Newlines end a statement where the statement could end:
a list continues after its ``,`` or ``->``, and ``( ) [ ] { } < >`` hold their contents across
lines. ``data { }`` on the line of a statement belongs to it; on a line of its own in a module
body (or at the top of a file) it belongs to the module (or the file).
"""
from __future__ import annotations

import re
from fractions import Fraction

from . import syntax
from ..facts import sets
from .expr import UNITS, FUNCTIONS, evaluate, make, parse_expr, params_of
from .tokens import FkSyntaxError, TokenList, Tok, fail, is_name, tokenize

__all__ = ["FkSyntaxError", "parse", "parse_file", "OLD_KINDS", "OLD_WORDS"]

#: M6: the kinds of the old core, now library modules
OLD_KINDS = ("Machine", "AsmRow", "Row", "Bus", "Chest", "Entity")
_KIND_ADVICE = ("import it from the library: `import {k} from \"machines.fk\"`, then "
                "`name = {k}<...> @(x, y)`; the core has Stack and Literal only (M6, M29)")

#: the words of statements that older forms had, and the line to write instead (M4)
OLD_WORDS = {
    "size": "module Name box (0, 0) (W-1, H-1)   (an area is a box or a shape about the origin, G25)",
    "cover": "covers are compile steps (M31); a power net is `power name: a.port -> b.port` (M26)",
    "copper": "`power name: a.port -> b.port` for a switch (M26); poles are placed by the power cover",
    "robots": "covers are compile steps (M31): call the robot cover in the make script",
    "lanes": "ask lanes in the make script; in source a net is `net name: a.out -> b.in`",
    "width": "a net's width is asked in the make script (H3, P2)",
    "lane": "a lane is written on a port's side, `@wL` (G14); a net's lane is asked in the make script",
    "when": "write the wire and a `set` (Y5): `wire w red: a.out -> b.in` and `set b: ...`",
    "assert": "ask in the make script (a check on the result), not in source",
    "bundle": "name the nets one by one; grouping is the make script's",
    "settings": "router settings are given to the router in the make script (P2)",
    "ladder": "router settings are given to the router in the make script (P2)",
    "state": "write the wires and `set` lines the behaviour needs (Y5, Y8)",
    "require": "write the wires and `set` lines the behaviour needs (Y5, Y8)",
    "expect": "check in the make script, not in source",
    "cycle": "write the wires and `set` lines the behaviour needs (Y5, Y8)",
    "fails": "check in the make script, not in source",
    "within": "a route's area is the make script's choice",
    "avoid": "a route's area is the make script's choice",
}
_NET_OLD = {"items": "the items come from the ports; give them on the ports",
            "width": "a net's width is asked in the make script (H3, P2)",
            "lane": "a lane is written on a port's side, `@wL` (G14)",
            "lanes": "ask lanes in the make script (H3)",
            "when": "write the wire and a `set` (Y5)",
            "straight": "ask it of the router in the make script (P2)",
            "split": "ask it in the make script (H3)",
            "accept": "ask it of the router in the make script (P2)",
            "each": "write one net with `[*]` ends, `net n: a[*].out -> b[*].in` (M22)",
            "within": "a route's area is the make script's choice",
            "avoid": "a route's area is the make script's choice"}

_STATEMENT_WORDS = ("port", "net", "power", "signal", "wire", "set", "seed", "unroute", "data")
_FILE_WORDS = ("import", "kind", "module", "param")
_KEYWORDS = _STATEMENT_WORDS + _FILE_WORDS + ("box", "shape")
_FORMS = {
    "inst": "name = Kind<param=value, ...> @(x, y, rot r)",
    "port": "port name: in|out ITEMS @side [rate=RATE]   |   port name: in|out @ENTITY.fluidN   |   "
            "port name: wire|power ENTITY.CONNECTOR",
    "net": "net name [reach belt|reach lane|balance belt|balance lane|any] [hold] [limited \"TEXT\"]: "
           "a.out [rate=RATE] -> b.in [rate=RATE] [intermittent]",
    "power": "power name: sw.right -> labfield.power",
    "signal": "signal name   or   signal name = signal-T",
    "wire": "wire name red|green: a.out, b.out -> c.in",
    "set": "set ENTITY: field = value, field = value",
    "interface": "interface Name<param, ...> { lane: out ITEMS [@TILES] [rate=RATE] "
                 "[limited \"TEXT\"] ... }   |   interface Name { line: track }   |   "
                 "interface Name { come: in track   go: out track @4 }",
    "track": "track name [wait]: a.e, b.w   or, one way, track name: a.e -> b.w, c.n",
    "plug": "plug name: Interface<param=value, ...> @(x, y, side)",
    "socket": "socket name: Interface<param=value, ...> @(x, y, side)",
    "seed": "seed NET: transport-belt 3,4 e",
    "unroute": "unroute NET",
    "module": "module Name [buffer] <param, param=default> box (x0, y0) (x1, y1) { ... }",
    "import": 'import Name, Name from "file.fk"',
    "kind": "kind Name = Kind<param=value, ...>",
    "param": "param name   or   param name = default",
    "data": "data { key = value, key = value }",
    "box": "box (x0, y0) (x1, y1)",
    "shape": "shape (x, y) (x, y) (x, y)",
}
_SIDE = re.compile(r"^([nesw])([LR]?)$")


def _dim_advice(text: str) -> str:
    w, h = (int(x) for x in text.split("x"))
    return f"box (0, 0) ({w - 1}, {h - 1})"


class _Parser:
    def __init__(self, toks: TokenList, path: str):
        self.t = toks
        self.i = 0
        self.path = path
        self.hint = ""          # the form of the statement being read: the advice when none is better
        self.slanted = ""       # the face being read, whose side may be written as an angle (RL5)

    # -- the cursor ------------------------------------------------------------------------
    def peek(self, k=0) -> Tok:
        return self.t[min(self.i + k, len(self.t) - 1)]

    def next(self) -> Tok:
        tok = self.t[self.i]
        if tok.kind != "eof":
            self.i += 1
        return tok

    def last_line(self) -> int:
        return self.t[self.i - 1].line if self.i else 0

    def same_line(self) -> bool:
        p = self.peek()
        return p.kind != "eof" and p.line == self.last_line()

    def at(self, text, k=0) -> bool:
        p = self.peek(k)
        return p.text == text and p.kind in ("op", "word")

    def accept(self, text):
        if self.at(text):
            return self.next()
        return None

    def err(self, where, msg, advice=""):
        fail(self.t, where, msg, advice or self.hint)

    def got(self, tok=None) -> str:
        tok = tok or self.peek()
        if tok.kind == "eof":
            return "the end of the file"
        return repr(tok.text)

    def expect(self, text, what=None, advice=""):
        if self.at(text):
            return self.next()
        self.err(self.peek(), f"expected {what or repr(text)}, got {self.got()}", advice)

    def word(self, what) -> Tok:
        tok = self.peek()
        if tok.kind != "word":
            if tok.kind == "dim":
                self.err(tok, f"{tok.text} is a size, which no longer exists (G25)",
                         _dim_advice(tok.text))
            self.err(tok, f"expected {what}, got {self.got()}")
        return self.next()

    def name(self, what) -> Tok:
        """A name that is being made: instance, module, port, net, signal, wire, parameter."""
        tok = self.word(what)
        if tok.text in _KEYWORDS:
            self.err(tok, f"{tok.text} is a word of the language, not a name for {what}")
        if not is_name(tok.text):
            self.err(tok, f"{tok.text!r} is not a name for {what}: names are letters, digits and _ "
                     "(dashes are for items)", re.sub(r"[^A-Za-z0-9_]", "_", tok.text))
        return tok

    # -- numbers -------------------------------------------------------------------------------
    def expr(self) -> syntax.Expr:
        try:
            e, self.i = parse_expr(self.t, self.i)
        except FkSyntaxError as ex:
            if ex.advice or not self.hint:
                raise
            raise FkSyntaxError(ex.path, ex.line, ex.msg, self.hint, ex.source) from None
        return e

    def cell_expr(self, what="a cell") -> syntax.Expr:
        """An expression where a whole number is expected: a fraction that needs no parameter is
        refused here (G23, M10); one with parameters is checked when the parameters are known."""
        tok = self.peek()
        e = self.expr()
        if not params_of(e):
            try:
                v = evaluate(e, {})
            except ZeroDivisionError:
                self.err(tok, f"{e.text}: division by zero")
            if v.denominator != 1:
                self.err(tok, f"{what} is {e.text} = {float(v):g}, not a whole number (G23)",
                         f"ceil({e.text}) or floor({e.text})")
        return e

    def unit_follows(self) -> bool:
        return self.at("/") and self.peek(1).kind == "word" and self.peek(1).text in UNITS

    def rate(self) -> syntax.Rate:
        """``EXPR/s``, ``EXPR/min``, ``EXPR/h``, ``(EXPR)/unit`` or ``0`` (M10)."""
        tok = self.peek()
        e = self.expr()
        if self.unit_follows():
            self.next()
            return syntax.Rate(e, self.next().text)
        if e.tree == ("num", 0):
            return syntax.Rate(e, "s")
        self.err(tok, f"a rate needs its unit, written outside the expression: {e.text}/s, "
                 f"{e.text}/min or {e.text}/h (M10)", f"rate=({e.text})/s")
        raise AssertionError

    # -- values ----------------------------------------------------------------------------------
    def starts_expr(self) -> bool:
        t = self.peek()
        if t.kind in ("num", "param", "dim"):
            return True
        if t.kind == "op" and t.text in ("(", "-", "+"):
            return True
        return t.kind == "word" and t.text in FUNCTIONS and self.at("(", 1)

    def value(self, field=None):
        """A value of an argument, a ``set`` field, a ``data`` key, a parameter default: an
        :class:`Expr`, a :class:`Rate`, a :class:`Word`, a quoted ``str``, a ``bool`` or a
        :class:`Raw`."""
        t = self.peek()
        if field == "rate":
            return self.rate()
        if t.kind == "str":
            self.next()
            return t.text[1:-1]
        if t.kind == "op" and t.text in ("{", "["):
            return syntax.Raw(self.raw())
        if t.kind == "word" and not self.starts_expr():
            self.next()
            if t.text in ("true", "false"):
                return t.text == "true"
            return syntax.Word(t.text)
        if self.starts_expr():
            e = self.expr()
            if self.unit_follows():
                self.next()
                return syntax.Rate(e, self.next().text)
            return e
        self.err(t, "a value is a number, an expression, $name, a word, a quoted string, "
                 f"{{key: value, ...}} or [value, ...], got {self.got()}")

    def raw(self):
        """The inside of a JSON-ish value (see ``syntax.Raw``)."""
        t = self.peek()
        if t.kind == "op" and t.text == "{":
            self.next()
            out = {}
            while not self.accept("}"):
                k = self.next()
                if k.kind not in ("word", "str"):
                    self.err(k, f"an object's key is a word or a quoted string, got {self.got(k)}")
                key = k.text[1:-1] if k.kind == "str" else k.text
                if key in out:
                    self.err(k, f"key {key} given twice")
                if not (self.accept(":") or self.accept("=")):
                    self.err(self.peek(), f"expected ':' after the key {key}, got {self.got()}")
                out[key] = self.raw()
                if not self.accept(",") and not self.at("}"):
                    self.err(self.peek(), f"expected ',' or '}}', got {self.got()}")
            return out
        if t.kind == "op" and t.text == "[":
            self.next()
            out = []
            while not self.accept("]"):
                tok = self.peek()
                v = self.raw()
                if self.at("*"):
                    # M38: NAME * N in a list is N copies of the word; only a bare word repeats
                    # (a number or $name times N is arithmetic, and raw() has read it whole)
                    if not isinstance(v, syntax.Word):
                        self.err(self.peek(), f"only a name repeats in a list: {self.got(tok)} * N "
                                 "is not a list entry (M38)", "[speed-module-2 * 2, "
                                 "productivity-module-2 * 2]")
                    self.next()
                    v = syntax.Repeat(v, self.cell_expr("a repeat count"))
                out.append(v)
                if not self.accept(",") and not self.at("]"):
                    self.err(self.peek(), f"expected ',' or ']', got {self.got()}")
            return out
        if t.kind == "str":
            self.next()
            return t.text[1:-1]
        if t.kind == "word" and not self.starts_expr():
            self.next()
            if t.text in ("true", "false"):
                return t.text == "true"
            if t.text == "null":
                return None
            return syntax.Word(t.text)
        if self.starts_expr():
            e = self.expr()
            if self.unit_follows():
                self.next()
                return syntax.Rate(e, self.next().text)
            tree = e.tree
            neg = False
            if tree[0] == "neg" and tree[1][0] == "num":
                neg, tree = True, tree[1]
            if tree[0] == "num":
                v = Fraction(tree[1])
                v = -v if neg else v
                return int(v) if v.denominator == 1 else float(v)
            return e
        self.err(t, "a value is a number, a quoted string, true, false, a word, "
                 f"{{key: value, ...}} or [value, ...], got {self.got()}")

    def data_opt(self):
        """``data { key = value, ... }`` on the line of the statement before it (M30)."""
        if self.at("data") and self.at("{", 1) and self.same_line():
            return self.data()
        return None

    def data(self) -> syntax.Data:
        self.expect("data")
        self.expect("{")
        items = []
        while not self.accept("}"):
            k = self.next()
            if k.kind not in ("word", "str"):
                self.err(k, f"a data key is a word or a quoted string, got {self.got(k)}")
            key = k.text[1:-1] if k.kind == "str" else k.text
            while self.at(".") and self.peek(1).kind == "word":
                self.next()
                key += "." + self.next().text
            self.expect("=", f"'=' after the data key {key}")
            items.append((key, self.value()))
            if not self.accept(",") and not self.at("}"):
                if self.peek().kind == "eof":
                    self.err(self.peek(), "data { is not closed")
        return syntax.Data(tuple(items))

    # -- refs --------------------------------------------------------------------------------------
    def index(self):
        self.expect("[")
        if self.accept("*"):
            idx = "*"
        else:
            neg = bool(self.accept("-"))
            tok = self.peek()
            if tok.kind != "num" or "." in tok.text:
                self.err(tok, f"an index is a whole number or *, got {self.got()}", "s[2], s[-1], s[*]")
            self.next()
            idx = -int(tok.text) if neg else int(tok.text)
        self.expect("]")
        return idx

    def ref(self, lanes=False) -> syntax.Ref:
        """``a/b[3]/c.port`` (M3, M22). ``lanes``: a face's lane may follow, ``c.face.lane`` (M46)."""
        first = self.peek()
        parts = []
        while True:
            w = self.word("a path (an instance name, then / and the next)")
            idx = self.index() if self.at("[") else None
            parts.append((w.text, idx))
            if self.at("/"):
                self.next()
                continue
            break
        port = None
        if self.at("."):
            self.next()
            port = self.word("a port name after '.'").text
            if self.at(".") and self.peek(1).kind == "word" and self.peek(1).text in ("l", "r"):
                # G14: a lane of a pair port, `s[0].ab_in.l`
                self.next()
                port += "." + self.next().text
            while lanes and self.at(".") and self.peek(1).kind == "word":
                self.next()                     # M46: a lane of a face, `s.o.iron`, `s.o.ab.l`
                port += "." + self.next().text
        return syntax.Ref(tuple(parts), port, first.line)

    # -- statements ----------------------------------------------------------------------------------
    def args(self):
        """``<name=value, flag, ...>`` of a kind or an instance (M5, M7)."""
        if not self.at("<"):
            return ()
        self.next()
        out = []
        while not self.accept(">"):
            tok = self.word("a parameter name")
            key = tok.text
            while self.at(".") and self.peek(1).kind == "word":
                self.next()
                key += "." + self.next().text
            if self.accept("="):
                vt = self.peek()
                val = self.value(key if key == "rate" else None)
                if key == "n" and isinstance(val, syntax.Word) and val.text == "auto":
                    self.err(vt, "n=auto: the toolkit never picks a value (M11)",
                             "n=COUNT, or n=$count with the count given by the make script")
            else:
                val = True
            out.append((key, val))
            if not self.accept(",") and not self.at(">"):
                self.err(self.peek(), f"expected ',' or '>' in the parameters, got {self.got()}")
        return tuple(out)

    def kind_name(self, param_ok=False) -> Tok:
        if param_ok and self.peek().kind == "param":
            return self.next()                  # M37: the kind a parameter names, at elaboration
        tok = self.word("a kind (Stack, Literal, a module or a kind)")
        # a name that is no module, kind, Stack or Literal in scope is refused by elaboration
        # (M6), which knows what the file imports; the old core's names are library modules now
        return tok

    def inst(self) -> syntax.Inst:
        name = self.name("an instance")
        self.expect("=")
        kind = self.kind_name(param_ok=True)
        args = self.args()
        if not self.at("@"):
            self.err(self.peek() if self.same_line() else name,
                     f"instance {name.text} has no place: every instance says where its origin "
                     "stands (G8, M5)", f"{name.text} = {kind.text}<...> @(x, y)")
        at = self.place() if self.at("(", 1) else self.mate()
        return syntax.Inst(name.text, kind.text, args, at, self.data_opt(), name.line)

    def mate(self) -> syntax.Mate:
        """``@s.o [by i] [to p.i [by o]]`` (M47, M48)."""
        line = self.expect("@").line

        def end():
            r = self.ref()
            by = None
            if self.at("by") and self.same_line():
                self.next()
                by = self.word("the face of this instance that meets it").text
            return r, by
        target, by = end()
        to = to_by = None
        if self.at("to") and self.same_line():
            self.next()
            to, to_by = end()
        return syntax.Mate(target, by, to, to_by, line)

    def items(self, name, way, form):
        """The items of an interface's lane: ``a, b`` or, a lane of the belt each, ``a | b``."""
        lanes, cur = [], []
        while True:
            tk = self.peek()
            if tk.kind == "word":
                cur.append(syntax.Word(self.item(name, way)))
            elif tk.kind == "param":
                self.next()
                cur.append(make(("param", tk.text[1:]), tk.line))
            else:
                self.err(tk, f"expected an item, got {self.got()}", form)
            if self.accept(","):
                continue
            lanes.append(tuple(cur))
            cur = []
            if not self.accept("|"):
                break
        if len(lanes) > 2:
            self.err(self.peek(), "a belt has at most two lanes, split by '|'", form)
        return tuple(lanes)

    def interface(self) -> syntax.Interface:
        self.hint = _FORMS["interface"]
        line = self.expect("interface").line
        name = self.name("an interface")
        params = self.params()
        self.expect("{", f"'{{' to begin the interface {name.text}", _FORMS["interface"])
        lanes = []
        while not self.accept("}"):
            n = self.name("a lane of the interface")
            form = f"{n.text}: out ITEMS"
            self.expect(":", "':' after the lane's name", form)
            t = self.peek()
            if t.kind != "word" or t.text not in ("in", "out", "track"):
                self.err(t, f"a lane is `in` or `out`, as the plug's items cross, got {self.got()}",
                         form)
            way = self.next().text
            track = way == "track" or (self.at("track") and self.same_line())        # RL4
            if track:
                items, way = (), "both" if way == "track" else way
                if way != "both":
                    self.next()
            else:
                items = self.items(n.text, way, form)
            at = rate = None
            if self.accept("@"):
                e = self.cell_expr("the lane's place, in tiles from the first lane")
                if e.tree[0] != "num" or e.tree[1] < 0:
                    self.err(t, "a lane's place is a whole number of tiles, 0 or more (M45)",
                             form + " @2")
                at = int(e.tree[1])
            if track and self.same_line() and (self.at("rate") or self.at("limited")):
                self.err(self.peek(), f"{n.text} is a track: it has no {self.peek().text} (RL4)")
            if self.at("rate") and self.at("=", 1) and self.same_line():
                r = self.next()
                self.next()
                rate = self.rate()
                if self.accept("|"):
                    rate = (rate, self.rate())
                if isinstance(rate, tuple) != (len(items) == 2):
                    self.err(r, f"lane {n.text} has {len(items)} item list"
                             + ("s, and so two rates" if len(items) == 2 else ", and so one rate")
                             + " (M45)", form + (" | ITEMS rate=RATE | RATE" if len(items) == 2
                                                 else " rate=RATE"))
            limited, limit = False, None
            if self.at("limited") and self.same_line():          # N8
                self.next()
                limited = True
                if self.peek().kind == "str":
                    limit = self.next().text[1:-1]
            if any(ln.name == n.text for ln in lanes):
                self.err(n, f"interface {name.text} has two lanes named {n.text} (M45)")
            last = lanes[-1].at + lanes[-1].track if lanes else -1
            at = last + 1 if at is None else at
            if at <= last:
                self.err(n, f"lane {n.text} stands at tile {at}, not after the lane before it, at "
                         f"tile {last} (M45)")
            lanes.append(syntax.Lane(n.text, way, items, at, rate, limited, limit,
                                     n.line, track))
        if not lanes:
            self.err(name, f"interface {name.text} has no lanes (M45)", _FORMS["interface"])
        if any(ln.track for ln in lanes) and [(ln.way, ln.at) for ln in lanes if ln.track] not in (
                [("both", 0)], [("in", 0), ("out", 4)]) or len({ln.track for ln in lanes}) > 1:
            self.err(name, f"interface {name.text}: a rail port is one track used both ways, or two "
                     "that stand 4 tiles apart, `in` first, for trains keep to the right; it has no "
                     "belts beside them (RL4)",
                     f"interface {name.text} {{ line: track }}   or   interface {name.text} "
                     "{ come: in track   go: out track @4 }")
        self.hint = ""
        return syntax.Interface(name.text, params, tuple(lanes), line)

    def face(self) -> syntax.Face:
        """``plug NAME: Interface<...> @(x, y, side)`` (M46)."""
        role = self.next()
        name = self.name(f"a {role.text}")
        self.expect(":", f"':' after the {role.text}'s name", _FORMS[role.text])
        param = self.peek().kind == "param"                     # M50: the interface a parameter names
        kind = self.next() if param else self.word("an interface")
        if param and self.at("<"):
            self.err(self.peek(), f"{kind.text} brings its own values (M50)", f"{role.text} {name.text}: {kind.text} @(x, y, side)")
        args = () if param else self.args()
        tok = self.peek()
        self.slanted = f"{role.text} {name.text}: a port at an angle"
        at = self.portat(name.text, "in")
        self.slanted = ""
        if at.cell is None or at.lane is not None:
            self.err(tok, f"a {role.text} is written as the edge its first lane crosses (M46)",
                     f"{role.text} {name.text}: {kind.text} @(x, y, side)")
        return syntax.Face(name.text, role.text, kind.text, args, at, role.line)

    def place(self) -> syntax.Place:
        self.expect("@")
        self.expect("(", "'(' after '@'", "@(x, y)")
        x = self.cell_expr("x")
        self.expect(",", "',' between x and y", "@(x, y)")
        y = self.cell_expr("y")
        rot = None
        if self.accept(","):
            if not self.at("rot"):
                self.err(self.peek(), f"expected 'rot' after the cell, got {self.got()}",
                         "@(x, y, rot 1)")
            self.next()
            rot = self.cell_expr("rot")
        self.expect(")")
        return syntax.Place(x, y, rot)

    def cell(self, what="a cell"):
        """``(x, y)`` of whole-number expressions."""
        self.expect("(", f"'(' to begin {what}", "(x, y)")
        x = self.cell_expr("x")
        self.expect(",", "',' between x and y", "(x, y)")
        y = self.cell_expr("y")
        self.expect(")")
        return (x, y)

    def area(self) -> syntax.Area:
        tok = self.next()
        if tok.text == "box":
            return syntax.Area("box", (self.cell("the box's first corner"),
                                       self.cell("the box's second corner")), tok.line)
        cells = []
        while self.at("("):
            cells.append(self.cell("a vertex of the shape"))
        if len(cells) < 3:
            self.err(tok, "a shape has at least three vertices", "shape (0, 0) (2, 0) (2, 1)")
        return syntax.Area("shape", tuple(cells), tok.line)

    def side(self, tok: Tok):
        m = _SIDE.match(tok.text) if tok.kind == "word" else None
        if not m and self.slanted and re.fullmatch("[nesw]{2,3}", tok.text):
            self.err(tok, f"{self.slanted} ({tok.text}) is not supported yet: a rail port stands "
                     "straight across an edge, n, e, s or w (RL5)")
        if not m:
            self.err(tok, f"{tok.text!r} is not a side: n, e, s or w, with L or R for a lane (G14)",
                     "@w, @wL, @(x, y, w), @(x, y, wL)")
        return m.group(1), m.group(2) or None

    def port(self) -> syntax.Port:
        line = self.expect("port").line
        name = self.name("a port")
        names = ()
        if self.accept(","):
            # G14: two ports on one edge, a lane each, named in lane order (left first)
            second = self.name("the second lane's port")
            names = (name.text, second.text)
            if names[0] == names[1]:
                self.err(second, f"the two lanes of port {name.text} need two names (G14)",
                         f"port {name.text}_l, {name.text}_r: in a | b @(x, y, side)")
        self.expect(":", "':' after the port's name", f"port {name.text}: in ITEMS @side")
        t = self.peek()
        if t.kind == "word" and t.text in ("wire", "power"):
            if names:
                self.err(t, f"a {t.text} port has one name; two names are the two lanes of "
                         "an edge port (G14)", f"port {names[0]}: {t.text} ENTITY.CONNECTOR")
            self.next()
            ent = self.word("an entity of the module's Literal")
            self.expect(".", "'.' between the entity and its connector",
                        f"port {name.text}: {t.text} ENTITY.CONNECTOR")
            conn = self.word("a connector")
            return syntax.Port(name.text, t.text, entity=ent.text, connector=conn.text,
                               data=self.data_opt(), line=line)
        if t.kind != "word" or t.text not in ("in", "out"):
            self.err(t, f"a port is `in`, `out`, `wire` or `power`, got {self.got()}",
                     f"port {name.text}: in ITEMS @side")
        way = self.next().text
        lanes, cur = [], []
        while not self.at("@"):
            tk = self.peek()
            if tk.kind == "word" and not (tk.text in ("rate", "data") and self.at("=", 1)) \
                    and not (tk.text == "data" and self.at("{", 1)):
                cur.append(syntax.Word(self.item(name.text, way)))
            elif tk.kind == "param":
                self.next()
                cur.append(make(("param", tk.text[1:]), tk.line))
            else:
                self.err(tk, f"expected an item, ',', '|' or '@', got {self.got()}",
                         f"port {name.text}: {way} ITEMS @side")
            if self.accept(","):
                continue
            if self.accept("|"):
                lanes.append(tuple(cur))
                cur = []
                continue
            if not self.at("@"):
                self.err(self.peek(), f"expected ',', '|' or '@' after the item, got {self.got()}",
                         f"port {name.text}: {way} ITEMS @side")
        if cur or lanes:
            lanes.append(tuple(cur))
        if len(lanes) > 2:
            self.err(t, "a port has at most two lanes, split by '|'")
        at_tok = self.peek()
        at = self.portat(name.text, way)
        if len(lanes) == 2 and at.cells is not None:
            # M17: a cells port is the machine's cells, with no lanes
            items = ", ".join(", ".join(getattr(i, "text", str(i)) for i in ln) for ln in lanes)
            self.err(at_tok, "a cells port has no lanes: list its items with commas (M17)",
                     f"port {name.text}: {way} {items} @cells ...")
        if names and len(lanes) != 2:
            self.err(at_tok, f"two names are the two lanes of one edge: write both lanes' "
                     "items, split by '|' (G14)",
                     f"port {names[0]}, {names[1]}: {way} LEFT | RIGHT @(x, y, side)")
        if len(lanes) == 2 and at.lane is not None:
            self.err(at_tok, "a port of two lanes names no lane on its side: its items say the "
                     "two lanes (G14)", f"port {name.text}: {way} a | b @(x, y, side)")
        rate = None
        if self.at("rate") and self.at("=", 1) and self.same_line():
            self.next()
            self.next()
            rate = self.rate()
        kind = "cell" if at.cells is not None else "edge"
        return syntax.Port(name.text, kind, way, tuple(lanes), at, rate, data=self.data_opt(),
                           line=line, names=names)

    def item(self, name, way) -> str:
        """One item of a port's list: a name (``iron-plate``, ``iron-plate@rare``, M35) or a set
        name (N12): ``all``, ``fuel``, ``fuel CATEGORY``, each with ``@quality`` or a range
        ``@low..high``. A set name is kept as written, ``fuel chemical@rare``; matching reads it
        through ``fk.facts.sets`` (N13)."""
        tok = self.next()
        text = tok.text
        head, sep, q = text.partition("@")
        if head not in sets.SET_WORDS:
            return text
        cat = None
        if head == "fuel" and self.peek().kind == "word" and self.same_line() \
                and not (self.peek().text in ("rate", "data")) and not q:
            c = self.next().text                     # fuel CATEGORY[@quality]
            cat, _, q = c.partition("@")
        # a range: the tokenizer reads `all@rare..legendary` as `all@rare` `.` `.` `legendary`
        if q and self.at(".") and self.at(".", 1) and self.peek(2).kind == "word":
            self.next()
            self.next()
            q = f"{q}..{self.next().text}"
        out = head + (f" {cat}" if cat else "") + (f"@{q}" if q else "")
        try:
            sets.parse(out)
        except ValueError as err:
            self.err(tok, str(err), f"port {name}: {way} all@rare @side   or   "
                     f"port {name}: {way} fuel chemical @side")
        return out

    def portat(self, name, way) -> syntax.PortAt:
        self.expect("@")
        t = self.peek()
        if t.kind == "word" and t.text == "cells":
            self.next()
            cells = []
            while self.at("(") or self.at("box"):
                if self.at("box"):
                    self.next()
                    cells.append((self.cell("the box's first corner"),
                                  self.cell("the box's second corner")))
                else:
                    cells.append(self.cell())
            if not cells:
                self.err(self.peek(), "`@cells` is followed by cells, boxes of cells, or both",
                         f"port {name}: {way} @cells (x, y) box (x0, y0) (x1, y1)")
            return syntax.PortAt(cells=tuple(cells))
        if t.kind == "op" and t.text == "(":
            self.next()
            x = self.cell_expr("x")
            self.expect(",", "',' between x and y", "@(x, y, side)")
            y = self.cell_expr("y")
            self.expect(",", "',' before the side: a pinned port is written as its edge (G14)",
                        "@(x, y, side)")
            side, lane = self.side(self.next())
            self.expect(")")
            return syntax.PortAt(side, lane, (x, y))
        if t.kind == "word" and self.at(".", 1):
            return self.fluid_at(name, way)
        if t.kind == "word":
            side, lane = self.side(self.next())
            return syntax.PortAt(side, lane)
        self.err(t, f"expected a side, '(' or `cells` after '@', got {self.got()}",
                 f"port {name}: {way} @w")

    def fluid_at(self, name, way) -> syntax.PortAt:
        """``@ENTITY.fluidN`` (M39): the pipe connection of fluid box N of an entity of the
        module's Literal, numbered as the game numbers the entity's boxes."""
        ent = self.next()
        self.expect(".")
        c = self.peek()
        m = re.fullmatch(r"fluid([1-9][0-9]*)", c.text) if c.kind == "word" else None
        if not m:
            self.err(c, f"a port at an entity names one of its fluid boxes, fluid1, fluid2, ..., "
                     f"got {self.got(c)} (M39)", f"port {name}: {way} @{ent.text}.fluid1")
        self.next()
        return syntax.PortAt(fluid=(ent.text, int(m.group(1))))

    def conn(self) -> syntax.Conn:
        ref = self.ref(lanes=True)
        rate, inter, duty = None, False, None
        while self.peek().kind == "word" and self.same_line():
            t = self.peek()
            if t.text == "rate" and self.at("=", 1):
                self.next()
                self.next()
                rate = self.rate()
            elif t.text == "duty" and self.at("=", 1):
                self.next()
                self.next()
                duty = self.expr()
            elif t.text == "intermittent":
                self.next()
                inter = True
            else:
                break
        if inter and rate is None:
            self.err(ref.line, f"{ref} is intermittent and states no rate: the route must carry a "
                     "rate at the connection (M25, A6)", f"{ref} rate=RATE intermittent")
        return syntax.Conn(ref, rate, inter, duty)

    def conns(self):
        out = [self.conn()]
        while self.accept(","):
            out.append(self.conn())
        return tuple(out)

    def net(self) -> syntax.Net:
        line = self.expect("net").line
        name = self.name("a net")
        reach, hold, limited, limit = None, False, False, None
        while not self.at(":"):
            t = self.peek()
            if t.kind != "word":
                self.expect(":", "':' after the net's words")
            w = t.text
            if w in ("reach", "balance"):
                self.next()
                lvl = self.peek()
                if lvl.kind != "word" or lvl.text not in ("belt", "lane"):
                    self.err(lvl, f"{w} is followed by belt or lane, got {self.got(lvl)}",
                             f"net {name.text} {w} belt: ...")
                self.next()
                if reach:
                    self.err(t, f"net {name.text} has two reach modes")
                reach = f"{w} {lvl.text}"
            elif w == "any":
                self.next()
                if reach:
                    self.err(t, f"net {name.text} has two reach modes")
                reach = "any"
            elif w == "hold":
                self.next()
                hold = True
            elif w == "limited":
                self.next()
                limited = True
                if self.peek().kind == "str":                   # N8: the limit's text
                    limit = self.next().text[1:-1]
            elif w in _NET_OLD:
                self.err(t, f"a net takes no `{w}` (M24)",
                         f"net {name.text}: ...   ({_NET_OLD[w]})")
            elif w == "rate":
                self.err(t, f"net {name.text} rate=: a net has no rate of its own (A5)",
                         f"net {name.text}: a.out -> b.in rate=2/s")
            else:
                self.err(t, f"{w!r} is not a net word: a net takes a reach mode "
                         f"({', '.join(syntax.REACH_MODES)}), hold and limited (M24)")
        self.expect(":")
        drivers = self.conns()
        self.expect("->", "'->' between the drivers and the consumers",
                    f"net {name.text}: a.out -> b.in")
        consumers = self.conns()
        if self.at("->"):
            self.err(self.peek(), f"net {name.text} has drivers and consumers: one '->' (M23)",
                     f"two nets: net {name.text}: a.out -> b.in   and   net {name.text}2: b.out -> c.in")
        return syntax.Net(name.text, drivers, consumers, reach, hold, limited, self.data_opt(), line,
                          limit)

    def track(self) -> syntax.Track:
        """``track NAME [wait]: PORT, PORT`` or, one way, ``PORT, PORT -> PORT, PORT`` (RL6)."""
        line = self.expect("track").line
        name = self.name("a train net")
        form = f"track {name.text}: a.e, b.w"
        wait = self.accept("wait") is not None if self.at("wait") else False
        self.expect(":", "':' after the train net's name; the one word it takes is `wait` (RL6)", form)
        def refs():
            out = [self.ref()]
            while self.accept(","):
                out.append(self.ref())
            return tuple(out)
        ports = refs()
        to = refs() if self.accept("->") else ()
        if self.at("->") or self.at("rate"):
            self.err(self.peek(), f"train net {name.text} has rail ports only, with commas between them and at most "
                     "one arrow: no items and no rate (RL6)", form)
        return syntax.Track(name.text, ports, wait, to, line)

    def power(self) -> syntax.PowerNet:
        line = self.expect("power").line
        name = self.name("a power net")
        self.expect(":", "':'", f"power {name.text}: sw.right -> labfield.power")
        src = self.ref()
        self.expect("->", "'->'", f"power {name.text}: sw.right -> labfield.power")
        dst = self.ref()
        return syntax.PowerNet(name.text, src, dst, line)

    def signal(self) -> syntax.Signal:
        line = self.expect("signal").line
        name = self.name("a signal")
        pinned = None
        if self.accept("="):
            t = self.peek()
            if t.kind == "param":
                pinned = self.next().text
            else:
                pinned = self.word("a game signal (signal-T, iron-plate)").text
        return syntax.Signal(name.text, pinned, line)

    def end(self) -> syntax.WireEnd:
        ref = self.ref()
        return syntax.WireEnd(syntax.Ref(ref.parts, None, ref.line), ref.port)

    def wire(self) -> syntax.Wire:
        line = self.expect("wire").line
        name = self.name("a wire")
        c = self.peek()
        if c.kind != "word" or c.text not in ("red", "green"):
            self.err(c, f"a wire is red or green, got {self.got(c)}",
                     f"wire {name.text} red: a.out -> b.in")
        self.next()
        self.expect(":", "':'", f"wire {name.text} {c.text}: a.out -> b.in")
        drivers = [self.end()]
        while self.accept(","):
            drivers.append(self.end())
        self.expect("->", "'->'", f"wire {name.text} {c.text}: a.out -> b.in")
        readers = [self.end()]
        while self.accept(","):
            readers.append(self.end())
        return syntax.Wire(name.text, c.text, tuple(drivers), tuple(readers), line)

    def set_(self) -> syntax.Set:
        line = self.expect("set").line
        ent = self.ref()
        if ent.port:
            self.err(line, f"set names an entity, not {ent}", f"set {ent.path}: field = value")
        self.expect(":", "':' after the entity", f"set {ent.path}: field = value")
        fields = []
        while True:
            f = self.word("a field")
            key = f.text
            while self.at(".") and self.peek(1).kind == "word":
                self.next()
                key += "." + self.next().text
            self.expect("=", f"'=' after the field {key}", f"set {ent.path}: {key} = value")
            fields.append((key, self.value()))
            if not self.accept(","):
                break
        return syntax.Set(ent, tuple(fields), line)

    def seed(self) -> syntax.Seed:
        tok = self.expect("seed")
        ref = self.ref()
        colon = self.expect(":", "':' after the net", "seed NET: transport-belt 3,4 e")
        text = self.t.lines[colon.line - 1][colon.end:]
        text = re.sub(r"\s#.*$", "", text).strip()
        while self.peek().kind != "eof" and self.peek().line == colon.line:
            self.next()
        if not text:
            self.err(tok, "seed has no entity line", f"seed {ref}: transport-belt 3,4 e")
        return syntax.Seed(str(ref), text, tok.line)

    def unroute(self) -> syntax.Unroute:
        line = self.expect("unroute").line
        return syntax.Unroute(str(self.ref()), line)

    def statement(self):
        t = self.peek()
        if t.kind == "dim":
            self.err(t, f"{t.text} is a size, which no longer exists (G25)", _dim_advice(t.text))
        if t.kind != "word":
            self.err(t, f"expected a statement, got {self.got()}",
                     "name = Kind<...> @(x, y)")
        w = t.text
        self.hint = _FORMS["inst"] if (self.at("=", 1) and w not in _KEYWORDS) \
            else _FORMS.get(w, "")
        if self.at("=", 1) and w not in _KEYWORDS:
            node = self.inst()
        elif w == "port":
            node = self.port()
        elif w in ("plug", "socket") and self.peek(1).kind == "word":
            node = self.face()
        elif w == "net":
            node = self.net()
        elif w == "track" and self.peek(1).kind == "word":
            node = self.track()
        elif w == "power":
            node = self.power()
        elif w == "signal":
            node = self.signal()
        elif w == "wire":
            node = self.wire()
        elif w == "set":
            node = self.set_()
        elif w == "seed":
            node = self.seed()
        elif w == "unroute":
            node = self.unroute()
        elif w in OLD_WORDS:
            self.err(t, f"`{w}` is a word of an older form", OLD_WORDS[w])
        elif w in OLD_KINDS:
            self.err(t, f"{w}<...> is not a core kind (M6)", _KIND_ADVICE.format(k=w))
        elif w in ("import", "kind", "module", "param"):
            where = {"import": "at the top of the file", "kind": "at the top level of the file",
                     "module": "at the top level of the file, not inside a module",
                     "param": "in the module's header: module Name<param, ...>"}[w]
            self.err(t, f"`{w}` is written {where}")
        elif w in ("box", "shape"):
            self.err(t, f"a module's area is written on its first line (G25, M13)",
                     "module Name box (x0, y0) (x1, y1) {")
        else:
            self.err(t, f"{w!r} begins no statement",
                     "name = Kind<...> @(x, y)   or one of: port, net, track, power, signal, wire, "
                     "set, seed, unroute, data")
        # the statement ends at the end of its line unless a list continues
        n = self.peek()
        if n.kind != "eof" and n.line == self.last_line() and n.text != "}":
            if n.text == "when" or n.text in OLD_WORDS:
                self.err(n, f"`{n.text}` is a word of an older form", OLD_WORDS.get(n.text, ""))
            self.err(n, f"unexpected {self.got(n)} after the end of the statement")
        return node

    # -- module and file ------------------------------------------------------------------------------
    def params(self):
        out = []
        if not self.at("<"):
            return ()
        self.next()
        while not self.accept(">"):
            n = self.name("a parameter")
            if self.accept("="):
                out.append(syntax.Param(n.text, self.value(), True, n.line))
            else:
                out.append(syntax.Param(n.text, None, False, n.line))
            if not self.accept(",") and not self.at(">"):
                self.err(self.peek(), f"expected ',' or '>' in the parameters, got {self.got()}")
        return tuple(out)

    def module(self) -> syntax.Module:
        self.hint = _FORMS["module"]
        line = self.expect("module").line
        name = self.name("a module")
        if self.at("size") or self.peek().kind == "dim":
            t = self.peek()
            dim = t if t.kind == "dim" else self.peek(1)
            adv = _dim_advice(dim.text) if dim.kind == "dim" else "box (0, 0) (W-1, H-1)"
            self.err(t, "`size` is a word of an older form: an area is a box or a shape (G25)",
                     f"module {name.text} {adv}")
        buffer = bool(self.accept("buffer"))                     # M32
        params = self.params()
        if self.at("buffer") and not buffer:
            buffer = bool(self.next())
        area = self.area() if self.at("box") or self.at("shape") else None
        if self.at("buffer"):
            if buffer:
                self.err(self.peek(), f"module {name.text} says buffer twice")
            buffer = bool(self.next())
        if not self.at("{"):
            self.err(self.peek(), f"expected '{{' to begin the module {name.text}, got {self.got()}",
                     f"module {name.text}<...> box (x0, y0) (x1, y1) {{")
        self.next()
        body, data = [], None
        while not self.at("}"):
            if self.peek().kind == "eof":
                self.err(line, f"module {name.text} is not closed: expected '}}'")
            if self.at("data") and self.at("{", 1):
                self.hint = _FORMS["data"]
                if data is not None:
                    self.err(self.peek(), f"module {name.text} has two data blocks")
                data = self.data()
                continue
            body.append(self.statement())
        self.next()
        self.hint = ""
        return syntax.Module(name.text, params, area, tuple(body), data, line, buffer)

    def import_(self) -> syntax.Import:
        self.hint = _FORMS["import"]
        line = self.expect("import").line
        names = [self.name("a module or kind to import").text]
        while self.accept(","):
            names.append(self.name("a module or kind to import").text)
        self.expect("from", "'from' after the imported names", 'import Name from "file.fk"')
        f = self.peek()
        if f.kind != "str":
            self.err(f, f"expected a quoted file name, got {self.got()}",
                     f'import {", ".join(names)} from "file.fk"')
        self.next()
        return syntax.Import(tuple(names), f.text[1:-1], line)

    def kind_def(self) -> syntax.KindDef:
        self.hint = _FORMS["kind"]
        line = self.expect("kind").line
        name = self.name("a kind")
        self.expect("=", "'='", f"kind {name.text} = Kind<...>")
        if self.peek().kind == "param":
            self.err(self.peek(), f"kind {name.text} = {self.peek().text}: a kind line names a kind, "
                     "not a parameter (M7); a parameter names an instance's kind (M37)",
                     f"name = {self.peek().text}<...> @(x, y)")
        k = self.kind_name()
        return syntax.KindDef(name.text, k.text, self.args(), line)

    def param(self) -> syntax.Param:
        self.hint = _FORMS["param"]
        line = self.expect("param").line
        n = self.name("a parameter")
        if self.accept("="):
            return syntax.Param(n.text, self.value(), True, line)
        return syntax.Param(n.text, None, False, line)

    def file(self, path) -> syntax.File:
        imports, kinds, mods, params, body, faces = [], [], [], [], [], []
        area, data = None, None
        while self.peek().kind != "eof":
            t = self.peek()
            w = t.text if t.kind == "word" else ""
            if w == "import":
                imports.append(self.import_())
            elif w == "kind" and not self.at("=", 1):
                kinds.append(self.kind_def())
            elif w == "module":
                mods.append(self.module())
            elif w == "param":
                params.append(self.param())
            elif w == "interface" and self.peek(1).kind == "word":
                faces.append(self.interface())
            elif w in ("box", "shape"):
                self.hint = _FORMS[w]
                if area is not None:
                    self.err(t, "a file has one area")
                area = self.area()
            elif w == "data" and self.at("{", 1):
                self.hint = _FORMS["data"]
                if data is not None:
                    self.err(t, "a file has one data block")
                data = self.data()
            else:
                self.hint = ""
                body.append(self.statement())
        stem = re.split(r"[\\/]", path)[-1].rsplit(".", 1)[0] or "top"
        top = syntax.Module(stem, tuple(params), area, tuple(body), data, 1)
        return syntax.File(path, tuple(imports), tuple(kinds), tuple(mods), top, data,
                           tuple(faces))


def parse(text: str, path: str = "<text>") -> syntax.File:
    """Source text -> its syntax tree."""
    toks = tokenize(text, path)
    return _Parser(toks, path).file(path)
    # TEST: M1 a file holds modules, kinds, parameters and top-level statements
    # TEST: M4 every refusal carries the line to write instead
    # TEST: M5 an instance line without @(x, y) is refused (G8: placed by its origin)
    # TEST: M6 `Machine<...>`, `AsmRow<...>`, `Bus<...>` are not core kinds
    # TEST: G14 @(x, y, side), @(x, y, wL), @w and @wL parse to the same PortAt fields
    # TEST: G23 M10 a fraction where a cell is expected is refused, naming ceil and floor
    # TEST: M24 a net takes a reach mode, hold and limited and no other word
    # TEST: N8 `limited "TEXT"` keeps its text on the net; a bare `limited` has none
    # TEST: M32 `module NAME buffer { }` parses to a Module with buffer set
    # TEST: N12 a port lists `all`, `fuel`, `fuel chemical`, `all@rare..legendary` as set names
    # TEST: M35 `iron-plate@rare` is one item; `iron-plate@normal` reads as `iron-plate`
    # TEST: M25 intermittent without rate= is refused
    # TEST: M22 s[k].p, s[-1].p and s[*].p parse to indexed Ref parts


def parse_file(path: str) -> syntax.File:
    """A ``.fk`` file -> its syntax tree. Imports are not followed here (``fk.design.source``)."""
    with open(path, encoding="utf-8") as f:
        return parse(f.read(), path)
