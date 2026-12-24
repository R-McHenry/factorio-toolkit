"""Syntax nodes back to ``.fk`` text, in the canonical form (M4).

``text_of(node)`` prints one statement (or a whole module, or a file) so that parsing it gives
the same tree. A refusal's advice and the tools that write source from a game (``fk seeds``) use
it.
"""
from __future__ import annotations

import re

from . import syntax as S

__all__ = ["text_of", "value_text", "rate_text"]

_PLAIN_WORD = re.compile(r"^[A-Za-z_][A-Za-z0-9_\-]*(@[a-z]+)?$")


def rate_text(r: S.Rate) -> str:
    t = r.expr.tree
    inner = r.expr.text
    if t[0] in ("+", "-", "*", "/"):
        inner = f"({inner})"
    if t == ("num", 0) and r.per == "s":
        return "0"
    return f"{inner}/{r.per}"


def _raw_text(v) -> str:
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {_raw_text(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_raw_text(x) for x in v) + "]"
    if isinstance(v, S.Repeat):
        return f"{v.word.text} * {v.count.text}"             # M38
    return value_text(v)


def value_text(v) -> str:
    """A value of an argument, a ``set`` field or a ``data`` key."""
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, S.Rate):
        return rate_text(v)
    if isinstance(v, S.Expr):
        return v.text
    if isinstance(v, S.Word):
        return v.text
    if isinstance(v, S.Raw):
        return _raw_text(v.value)
    if isinstance(v, str):
        return '"' + v + '"'
    if isinstance(v, float):
        return _float_text(v)
    return str(v)


def _float_text(v: float) -> str:
    """A float as the tokenizer reads it back (M28, Y8): plain decimal digits, never an exponent,
    and always a point, so it reads back as the same float and not as a whole number."""
    import math
    from decimal import Decimal
    if not math.isfinite(v):
        return repr(v)
    t = format(Decimal(repr(v)), "f")
    return t if "." in t else t + ".0"


def _cell(c) -> str:
    return f"({c[0].text}, {c[1].text})"


def _args(args) -> str:
    if not args:
        return ""
    return "<" + ", ".join(k if v is True else f"{k}={value_text(v)}" for k, v in args) + ">"


def _data(d) -> str:
    if d is None:
        return ""
    return "data { " + ", ".join(f"{k} = {value_text(v)}" for k, v in d.items) + " }"


def _tail(*parts) -> str:
    return " ".join(p for p in parts if p)


def _conn(c: S.Conn) -> str:
    out = str(c.ref)
    if c.rate is not None:
        out += f" rate={rate_text(c.rate)}"
    if c.intermittent:
        out += " intermittent"
    if c.duty is not None:
        out += f" duty={c.duty.text}"
    return out


def _item(i) -> str:
    return i.text if isinstance(i, S.Expr) else str(i)


def _portat(a: S.PortAt) -> str:
    if a.fluid is not None:
        return f"@{a.fluid[0]}.fluid{a.fluid[1]}"           # M39
    if a.cells is not None:
        return "@cells " + " ".join(f"box {_cell(c[0])} {_cell(c[1])}" if S.is_box(c)
                                    else _cell(c) for c in a.cells)
    side = (a.side or "") + (a.lane or "")
    if a.cell is not None:
        return f"@({a.cell[0].text}, {a.cell[1].text}, {side})"
    return f"@{side}"


def _area(a: S.Area) -> str:
    return a.kind + " " + " ".join(_cell(c) for c in a.cells)


def _param(p: S.Param) -> str:
    return f"{p.name} = {value_text(p.default)}" if p.has_default else p.name


def text_of(node, indent: str = "") -> str:
    """The canonical source text of a syntax node."""
    n = node
    if isinstance(n, S.Expr):
        return n.text
    if isinstance(n, S.Rate):
        return rate_text(n)
    if isinstance(n, S.Ref):
        return str(n)
    if isinstance(n, S.Area):
        return _area(n)
    if isinstance(n, S.Place):
        r = f", rot {n.rot.text}" if n.rot is not None else ""
        return f"@({n.x.text}, {n.y.text}{r})"
    if isinstance(n, S.Mate):
        to = "" if n.to is None else f" to {n.to}" + (f" by {n.to_by}" if n.to_by else "")
        return f"@{n.target}" + (f" by {n.by}" if n.by else "") + to
    if isinstance(n, S.Face):
        return f"{n.role} {n.name}: {n.kind}{_args(n.args)} {_portat(n.at)}"
    if isinstance(n, S.Interface):
        head = f"interface {n.name}" + ("<" + ", ".join(_param(p) for p in n.params) + ">"
                                        if n.params else "")
        out, last = [head + " {"], -1
        for ln in n.lanes:
            items = " | ".join(", ".join(_item(i) for i in lane) for lane in ln.items)
            if ln.track:
                items = "track"
            out.append("  " + _tail(f"{ln.name}:" + (f" {ln.way}" if ln.way != "both" else ""), items,
                                    f"@{ln.at}" if ln.at != last + 1 else "",
                                    "" if ln.rate is None else "rate=" + " | ".join(
                                        rate_text(r) for r in (ln.rate if isinstance(ln.rate, tuple)
                                                               else (ln.rate,))),
                                    "" if not ln.limited else "limited" + (
                                        f' "{ln.limit}"' if ln.limit is not None else "")))
            last = ln.at + ln.track
        return "\n".join(out + ["}"])
    if isinstance(n, S.Track):
        ends = [", ".join(str(p) for p in ps) for ps in (n.ports, n.to) if ps]
        return f"track {n.name}{' wait' * n.wait}: " + " -> ".join(ends)
    if isinstance(n, S.Data):
        return _data(n)
    if isinstance(n, S.Import):
        return f'import {", ".join(n.names)} from "{n.file}"'
    if isinstance(n, S.KindDef):
        return f"kind {n.name} = {n.kind}{_args(n.args)}"
    if isinstance(n, S.Param):
        return "param " + _param(n)
    if isinstance(n, S.Inst):
        return _tail(f"{n.name} = {n.kind}{_args(n.args)}", text_of(n.at), _data(n.data))
    if isinstance(n, S.PortAt):
        return _portat(n)
    if isinstance(n, S.Port):
        if n.kind in ("wire", "power"):
            return _tail(f"port {n.name}: {n.kind} {n.entity}.{n.connector}", _data(n.data))
        items = " | ".join(", ".join(_item(i) for i in lane) for lane in n.items)
        rate = f"rate={rate_text(n.rate)}" if n.rate is not None else ""
        name = ", ".join(n.names) if n.names else n.name          # G14: one name a lane
        return _tail(f"port {name}: {n.way}", items, _portat(n.at), rate, _data(n.data))
    if isinstance(n, S.Conn):
        return _conn(n)
    if isinstance(n, S.Net):
        words = []
        if n.reach:
            words.append(n.reach)
        if n.hold:
            words.append("hold")
        if n.limited:
            words.append("limited" + (' "' + n.limit + '"' if n.limit is not None else ""))
        head = _tail(f"net {n.name}", *words) + ":"
        return _tail(head, ", ".join(_conn(c) for c in n.drivers), "->",
                     ", ".join(_conn(c) for c in n.consumers), _data(n.data))
    if isinstance(n, S.PowerNet):
        return f"power {n.name}: {n.source} -> {n.target}"
    if isinstance(n, S.Signal):
        return f"signal {n.name}" + (f" = {n.pinned}" if n.pinned else "")
    if isinstance(n, S.WireEnd):
        return str(n.ref) + (f".{n.connector}" if n.connector else "")
    if isinstance(n, S.Wire):
        return (f"wire {n.name} {n.colour}: " + ", ".join(text_of(e) for e in n.drivers) + " -> "
                + ", ".join(text_of(e) for e in n.readers))
    if isinstance(n, S.Set):
        return f"set {n.entity}: " + ", ".join(f"{k} = {value_text(v)}" for k, v in n.fields)
    if isinstance(n, S.Seed):
        return f"seed {n.net}: {n.entity}"
    if isinstance(n, S.Unroute):
        return f"unroute {n.net}"
    if isinstance(n, S.Module):
        head = f"module {n.name}" + (" buffer" if n.buffer else "")
        if n.params:
            head += "<" + ", ".join(_param(p) for p in n.params) + ">"
        if n.area is not None:
            head += " " + _area(n.area)
        lines = [indent + head + " {"]
        for s in n.body:
            lines.append(indent + "  " + text_of(s))
        if n.data is not None:
            lines.append(indent + "  " + _data(n.data))
        lines.append(indent + "}")
        return "\n".join(lines)
    if isinstance(n, S.File):
        out = [text_of(i) for i in n.imports] + [text_of(k) for k in n.kinds]
        if n.top is not None:
            out += [text_of(p) for p in n.top.params]
            if n.top.area is not None:
                out.append(_area(n.top.area))
        out += [text_of(i) for i in n.interfaces]
        out += [text_of(m) for m in n.modules]
        if n.top is not None:
            out += [text_of(s) for s in n.top.body]
        if n.data is not None:
            out.append(_data(n.data))
        return "\n".join(out) + "\n"
    raise TypeError(f"text_of: not a syntax node: {type(node).__name__}")
