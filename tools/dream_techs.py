"""Build the dream's tech tree from Wube's factorio-data (github.com/wube/factorio-data).

    python tools/dream_techs.py FACTORIO_DATA_DIR [--version 2.0.77] [--mods space-age|base]
                                [-o fkcore/data/dream-techs.json]

FACTORIO_DATA_DIR is a checkout of factorio-data at the game's tag (2.0.77 for this toolkit's
catalog). The Lua is never run: a small reader parses the table constructors as data, resolves
the files' string locals, and applies the few statement shapes that edit technologies
(``data.raw.technology[...].field = ...``, ``table.insert(...)``, ``= nil`` and a numeric
``for``). It reads them in the game's load order:

    base technology.lua, elevated-rails, quality, recycler (2.1), space-age technology.lua, then the
    technology statements of space-age's base-data-updates.lua; then the recipe files, for
    the recipes that start disabled and no tech unlocks

The output is the dream format ``fkcore.dream.Techs`` reads: for each tech its prerequisites,
units, seconds per unit, packs per unit, recipe unlocks, and its research trigger (2.0's
trigger techs: craft-item, mine-entity, build-entity, ...). Infinite techs keep their count
formula. Not modelled: base's data-updates barrel recipes (fluid-handling unlocks the barrel
fill/empty recipes the game generates there).
"""
import argparse
import json
import os
import re
import sys


class LuaReadError(Exception):
    pass


# -- tokens -----------------------------------------------------------------------------------
_TOKEN = re.compile(r"""
    (?P<ws>\s+)
  | (?P<lcomment>--\[(?P<leq>=*)\[.*?\](?P=leq)\])
  | (?P<comment>--[^\n]*)
  | (?P<lstr>\[(?P<seq>=*)\[.*?\](?P=seq)\])
  | (?P<str>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')
  | (?P<num>0[xX][0-9a-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>\.\.\.|\.\.|==|~=|<=|>=|::|[-+*/%^\#<>=(){}\[\];:,.])
""", re.S | re.X)

KEYWORDS = {"and", "break", "do", "else", "elseif", "end", "false", "for", "function", "goto",
            "if", "in", "local", "nil", "not", "or", "repeat", "return", "then", "true",
            "until", "while"}


def tokens(text):
    out, i = [], 0
    while i < len(text):
        m = _TOKEN.match(text, i)
        if not m:
            raise LuaReadError(f"cannot read at {text[i:i + 30]!r}")
        i = m.end()
        kind = m.lastgroup
        if kind in ("ws", "comment", "lcomment"):
            continue
        s = m.group(kind) if kind not in ("lstr",) else m.group(0)
        if kind == "name":
            out.append(("kw" if s in KEYWORDS else "name", s))
        elif kind == "num":
            out.append(("num", float(int(s, 16)) if s[:2] in ("0x", "0X") else float(s)))
        elif kind == "str":
            out.append(("str", bytes(s[1:-1], "utf-8").decode("unicode_escape")))
        elif kind == "lstr":
            body = re.match(r"\[(=*)\[(.*)\]\1\]", s, re.S).group(2)
            out.append(("str", body[1:] if body.startswith("\n") else body))
        else:
            out.append(("op", s))
    out.append(("eof", None))
    return out


# -- values -----------------------------------------------------------------------------------
class Table:
    """A Lua table: ``h`` maps int and str keys to values."""

    def __init__(self, autoviv=False):
        self.h = {}
        self.autoviv = autoviv

    def get(self, k):
        k = _key(k)
        if k not in self.h and self.autoviv:
            self.h[k] = Table()
        return self.h.get(k)

    def set(self, k, v):
        k = _key(k)
        if v is None:
            self.h.pop(k, None)
        else:
            self.h[k] = v

    def length(self):
        n = 0
        while (n + 1) in self.h:
            n += 1
        return n

    def py(self):
        keys = list(self.h)
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [_py(self.h[k]) for k in sorted(keys)]
        if not keys:
            return []
        return {str(k): _py(v) for k, v in self.h.items()}


class Opaque:
    """A value the reader does not compute (a function call, an unknown name)."""

    def __init__(self, what):
        self.what = what

    def __repr__(self):
        return f"<{self.what}>"


def _key(k):
    if isinstance(k, float) and k.is_integer():
        return int(k)
    return k


def _py(v):
    if isinstance(v, Table):
        return v.py()
    if isinstance(v, Opaque):
        return None
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


# -- the reader -------------------------------------------------------------------------------
class Reader:
    """Parses and applies the statement shapes the technology files use."""

    def __init__(self, raw, functions=None, mods=()):
        self.raw = raw                       # data.raw, a Table
        self.mods = Table()                  # mods["quality"] and the like
        for m in mods:
            self.mods.set(m, "2")
        self.functions = functions or {}     # name -> python function for known helpers
        self.warnings = []

    def run(self, text, where):
        self.t, self.i, self.where = tokens(text), 0, where
        self.block({}, ("eof",))

    # token helpers
    def peek(self, k=0):
        return self.t[self.i + k]

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def accept(self, kind, val=None):
        tok = self.t[self.i]
        if tok[0] == kind and (val is None or tok[1] == val):
            self.i += 1
            return True
        return False

    def expect(self, kind, val=None):
        tok = self.take()
        if tok[0] != kind or (val is not None and tok[1] != val):
            raise LuaReadError(f"{self.where}: expected {val or kind}, got {tok[1]!r}")
        return tok[1]

    def at_end(self, ends):
        tok = self.peek()
        return tok[0] == "eof" or (tok[0] == "kw" and tok[1] in ends)

    # statements
    def block(self, env, ends):
        while not self.at_end(ends):
            self.statement(env)
            self.accept("op", ";")

    def skip_block(self):
        """Skip to the ``end`` that closes the current block."""
        depth = 1
        while depth:
            kind, val = self.take()
            if kind == "eof":
                raise LuaReadError(f"{self.where}: unclosed block")
            if kind == "kw" and val in ("function", "do", "if", "repeat"):
                depth += 1
            elif kind == "kw" and val in ("for", "while"):
                depth += 1
                while not (self.peek()[0] == "kw" and self.peek()[1] == "do"):
                    self.take()
                self.take()
            elif kind == "kw" and val in ("end", "until"):
                depth -= 1

    def skip_branch(self):
        """Skip to the elseif, else or end that closes this branch of an if (not taken)."""
        depth = 0
        while True:
            kind, val = self.peek()
            if kind == "eof":
                raise LuaReadError(f"{self.where}: unclosed if")
            if kind == "kw" and depth == 0 and val in ("elseif", "else", "end"):
                return
            self.take()
            if kind == "kw" and val in ("function", "do", "if", "repeat"):
                depth += 1
            elif kind == "kw" and val in ("for", "while"):
                depth += 1
                while not (self.peek()[0] == "kw" and self.peek()[1] == "do"):
                    self.take()
                self.take()
            elif kind == "kw" and val in ("end", "until"):
                depth -= 1

    def statement(self, env):
        kind, val = self.peek()
        if kind == "kw" and val == "local":
            self.take()
            if self.accept("kw", "function"):
                self.expect("name")
                self.skip_function()
                return
            names = [self.expect("name")]
            while self.accept("op", ","):
                names.append(self.expect("name"))
            vals = []
            if self.accept("op", "="):
                vals = self.exprlist(env)
            for n, v in zip(names, vals + [None] * len(names)):
                env[n] = v
            return
        if kind == "kw" and val == "function":
            self.take()
            self.expect("name")
            while self.accept("op", ".") or self.accept("op", ":"):
                self.expect("name")
            self.skip_function()
            return
        if kind == "kw" and val == "for":
            self.take()
            var = self.expect("name")
            if not self.accept("op", "="):
                raise LuaReadError(f"{self.where}: only numeric for loops are read")
            a = self.expr(env)
            self.expect("op", ",")
            b = self.expr(env)
            step = self.expr(env) if self.accept("op", ",") else 1.0
            self.expect("kw", "do")
            start = self.i
            k = a
            ran = False
            while (step > 0 and k <= b) or (step < 0 and k >= b):
                self.i = start
                self.block({**env, var: k}, ("end",))
                ran = True
                k += step
            if not ran:
                self.i = start
                self.skip_block()
                return
            self.expect("kw", "end")
            return
        if kind == "kw" and val == "if":
            self.take()
            taken = False
            while True:
                cond = self.expr(env)
                self.expect("kw", "then")
                if not taken and cond not in (None, False) and not isinstance(cond, Opaque):
                    taken = True
                    self.block(env, ("elseif", "else", "end"))
                else:
                    if isinstance(cond, Opaque) and not taken:
                        self.warnings.append(f"{self.where}: an 'if' on {cond!r} skipped")
                    self.skip_branch()
                if self.accept("kw", "elseif"):
                    continue
                if self.accept("kw", "else"):
                    if taken:
                        self.skip_branch()
                    else:
                        self.block(env, ("end",))
                self.expect("kw", "end")
                return
        if kind == "kw" and val in ("while", "repeat", "do"):
            self.take()
            self.warnings.append(f"{self.where}: skipped an '{val}' block")
            self.skip_block()
            return
        if kind == "kw" and val == "return":
            self.take()
            if not self.at_end(("end", "eof")):
                self.exprlist(env)
            return
        # an assignment or a call
        target = self.suffixed(env, lvalue=True)
        if self.accept("op", "="):
            value = self.expr(env)
            obj, key = target
            if isinstance(obj, Table):
                obj.set(key, value)
            else:
                self.warnings.append(f"{self.where}: assignment to {obj!r}.{key} skipped")

    def skip_function(self):
        self.expect("op", "(")
        while not self.accept("op", ")"):
            self.take()
        self.skip_block()

    # expressions
    def exprlist(self, env):
        vals = [self.expr(env)]
        while self.accept("op", ","):
            vals.append(self.expr(env))
        return vals

    BINARY = [("or",), ("and",), ("<", ">", "<=", ">=", "~=", "=="), ("..",), ("+", "-"),
              ("*", "/", "%")]

    def expr(self, env, level=0):
        if level == len(self.BINARY):
            return self.unary(env)
        left = self.expr(env, level + 1)
        while True:
            kind, val = self.peek()
            if (kind in ("op", "kw")) and val in self.BINARY[level]:
                self.take()
                right = self.expr(env, level + (0 if val == ".." else 1))
                left = self.binop(val, left, right)
            else:
                return left

    def binop(self, op, a, b):
        if op == "or":
            return a if a not in (None, False) else b
        if op == "and":
            return b if a not in (None, False) else a
        if op == "==":
            return a == b
        if op == "~=":
            return a != b
        if isinstance(a, Opaque) or isinstance(b, Opaque):
            return Opaque(op)
        try:
            if op == "..":
                return _lstr(a) + _lstr(b)
            return {"<": lambda: a < b, ">": lambda: a > b, "<=": lambda: a <= b,
                    ">=": lambda: a >= b, "+": lambda: a + b, "-": lambda: a - b,
                    "*": lambda: a * b, "/": lambda: a / b, "%": lambda: a % b}[op]()
        except TypeError:
            return Opaque(op)

    def unary(self, env):
        if self.accept("op", "-"):
            v = self.unary(env)
            return -v if isinstance(v, float) else Opaque("-")
        if self.accept("kw", "not"):
            v = self.unary(env)
            return v in (None, False)
        if self.accept("op", "#"):
            v = self.unary(env)
            return float(v.length()) if isinstance(v, Table) else Opaque("#")
        v = self.power(env)
        return v

    def power(self, env):
        base = self.simple(env)
        if self.accept("op", "^"):
            e = self.unary(env)
            if isinstance(base, float) and isinstance(e, float):
                return base ** e
            return Opaque("^")
        return base

    def simple(self, env):
        kind, val = self.peek()
        if kind in ("num", "str"):
            self.take()
            return val
        if kind == "kw" and val in ("nil", "true", "false"):
            self.take()
            return {"nil": None, "true": True, "false": False}[val]
        if kind == "op" and val == "{":
            return self.table(env)
        if kind == "kw" and val == "function":
            self.take()
            self.skip_function()
            return Opaque("function")
        return self.suffixed(env)

    def suffixed(self, env, lvalue=False):
        """A name or (expr) with .field, [key], :method(args) and call suffixes. With lvalue,
        returns (object, key) for the last index when the expression ends in one."""
        kind, val = self.peek()
        if self.accept("op", "("):
            obj = self.expr(env)
            self.expect("op", ")")
            path = "(...)"
        else:
            name = self.expect("name")
            path = name
            if name in env:
                obj = env[name]
            elif name == "data":
                obj = "data"
            elif name == "table":
                obj = "table"
            elif name == "mods":
                obj = self.mods
            elif name in self.functions:
                obj = self.functions[name]
            else:
                obj = Opaque(name)
        last = None
        while True:
            kind, val = self.peek()
            if kind == "op" and val == ".":
                self.take()
                key = self.expect("name")
                last = (obj, key)
                obj = self.index(obj, key)
                path += "." + key
            elif kind == "op" and val == "[":
                self.take()
                key = self.expr(env)
                self.expect("op", "]")
                last = (obj, key)
                obj = self.index(obj, key)
                path += f"[{key!r}]"
            elif kind == "op" and val == ":":
                self.take()
                meth = self.expect("name")
                args = self.args(env)
                if obj == "data" and meth == "extend":
                    self.extend(args[0] if args else None)
                    obj = None
                else:
                    obj = Opaque(path + ":" + meth)
                last = None
            elif (kind == "op" and val in ("(", "{")) or kind == "str":
                args = self.args(env)
                obj = self.call(obj, path, args)
                last = None
            else:
                break
        if lvalue:
            return last if last else (None, None)
        return obj

    def index(self, obj, key):
        if obj == "data" and key == "raw":
            return self.raw
        if obj == "data" and key == "extend":
            return "data.extend"
        if obj == "table" and key == "insert":
            return "table.insert"
        if isinstance(obj, Table):
            return obj.get(key)
        return Opaque(f"{obj!r}.{key}")

    def call(self, fn, path, args):
        if fn == "table.insert":
            t = args[0]
            if not isinstance(t, Table):
                self.warnings.append(f"{self.where}: table.insert into {t!r} skipped")
                return None
            if len(args) == 2:
                t.set(t.length() + 1, args[1])
            else:
                pos = int(args[1])
                n = t.length()
                for j in range(n, pos - 1, -1):
                    t.set(j + 1, t.get(j))
                t.set(pos, args[2])
            return None
        if callable(fn):
            return fn(*args)
        return Opaque(path + "()")

    def args(self, env):
        kind, val = self.peek()
        if kind == "str":
            self.take()
            return [val]
        if kind == "op" and val == "{":
            return [self.table(env)]
        self.expect("op", "(")
        if self.accept("op", ")"):
            return []
        vals = self.exprlist(env)
        self.expect("op", ")")
        return vals

    def table(self, env):
        self.expect("op", "{")
        t = Table()
        n = 0
        while not self.accept("op", "}"):
            kind, val = self.peek()
            if kind == "op" and val == "[":
                self.take()
                k = self.expr(env)
                self.expect("op", "]")
                self.expect("op", "=")
                t.set(k, self.expr(env))
            elif kind == "name" and self.peek(1) == ("op", "="):
                self.take()
                self.take()
                t.set(val, self.expr(env))
            else:
                n += 1
                t.set(n, self.expr(env))
            if not (self.accept("op", ",") or self.accept("op", ";")):
                self.expect("op", "}")
                break
        return t

    def extend(self, lst):
        if not isinstance(lst, Table):
            raise LuaReadError(f"{self.where}: data:extend of {lst!r}")
        for j in range(1, lst.length() + 1):
            proto = lst.get(j)
            if not isinstance(proto, Table):
                self.warnings.append(f"{self.where}: data:extend item {proto!r} skipped")
                continue
            typ, name = proto.get("type"), proto.get("name")
            if not isinstance(typ, str) or not isinstance(name, str):
                self.warnings.append(f"{self.where}: a prototype without type or name skipped")
                continue
            self.raw.get(typ).set(name, proto)


def _lstr(v):
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else repr(v)
    if isinstance(v, str):
        return v
    raise TypeError(v)


# base's create_follower_upgrade, which builds follower-robot-count-1..4
def _follower(level, pack1, pack2, pack3, military, utility, production, count, addition):
    def tbl(d):
        t = Table()
        for k, v in d.items():
            t.set(k, v)
        return t

    def seq(items):
        t = Table()
        for j, v in enumerate(items, 1):
            t.set(j, v)
        return t

    lv = int(level)
    pre = ["defender"] if lv == 1 else [f"follower-robot-count-{lv - 1}"]
    if lv == 3:
        pre.append("chemical-science-pack")
    if lv == 4:
        pre.append("destroyer")
    ings = [seq([p, n]) for p, n in (("automation-science-pack", pack1),
                                      ("logistic-science-pack", pack2),
                                      ("chemical-science-pack", pack3),
                                      ("military-science-pack", military),
                                      ("utility-science-pack", utility),
                                      ("production-science-pack", production)) if n != 0]
    return tbl({"type": "technology", "name": f"follower-robot-count-{lv}",
                "effects": seq([tbl({"type": "maximum-following-robots-count",
                                     "modifier": addition})]),
                "prerequisites": seq(pre),
                "unit": tbl({"ingredients": seq(ings), "time": 30.0, "count": count}),
                "upgrade": True})


# -- the files --------------------------------------------------------------------------------
def tech_statements(text):
    """The top-level statements of a data-updates file that touch technologies: a statement
    starts at column 0 and runs to the next statement start."""
    lines = text.splitlines()
    starts = [i for i, ln in enumerate(lines)
              if re.match(r"[A-Za-z_]", ln) and not re.match(r"(end|else|elseif|until)\b", ln)]
    out = []
    for a, b in zip(starts, starts[1:] + [len(lines)]):
        stmt = "\n".join(lines[a:b])
        if re.search(r'data\.raw(\.technology|\["technology"\])', stmt):
            out.append(stmt)
    return "\n".join(out)


FILES = [
    ("base", "base/prototypes/technology.lua", False),
    ("elevated-rails", "elevated-rails/prototypes/technology/elevated-rails.lua", False),
    ("quality", "quality/prototypes/technology.lua", False),
    ("recycler", "recycler/data.lua", False),                 # 2.1 moved recycling here
    ("space-age", "space-age/prototypes/technology.lua", False),
    ("space-age", "space-age/base-data-updates.lua", True),
]


RECIPE_FILES = [
    ("base", "base/prototypes/recipe.lua"),
    ("space-age", "space-age/prototypes/recipe.lua"),
]


def load(root, mods):
    raw = Table(autoviv=True)
    rd = Reader(raw, {"create_follower_upgrade": _follower}, mods)
    for mod, rel, updates in FILES:
        if mod not in mods:
            continue
        with open(os.path.join(root, rel), encoding="utf-8") as fh:
            text = fh.read()
        rd.run(tech_statements(text) if updates else text, rel)
    for mod, rel in RECIPE_FILES:
        if mod in mods:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                rd.run(fh.read(), rel)
    return raw.get("technology").py(), raw.get("recipe").py(), rd.warnings


def trigger_of(t):
    tr = t.get("research_trigger")
    out = {"type": tr.get("type")}
    for k in ("item", "entity", "fluid", "amount", "count"):
        v = tr.get(k)
        if isinstance(v, dict):              # item = {name = ..., quality = ...}
            v = v.get("name")
        if v is not None:
            out[k] = v
    if "entity" not in out and tr.get("entities"):       # 2.1: entities = {...}
        ents = tr["entities"]
        out["entity"] = ents[0] if len(ents) == 1 else ents
    return out


def convert(raw, version, mods, recipes=None):
    techs = {}
    for name, t in sorted(raw.items()):
        if t.get("hidden"):
            continue
        u = t.get("unit") or {}
        packs = {}
        for ing in u.get("ingredients") or []:
            if isinstance(ing, dict):
                packs[ing.get("name")] = ing.get("amount")
            else:
                packs[ing[0]] = ing[1]
        eff = t.get("effects") or []
        unlocks = [e["recipe"] for e in eff if e.get("type") == "unlock-recipe"]
        other = sorted({e.get("type") for e in eff if e.get("type") != "unlock-recipe"})
        e = {"pre": list(t.get("prerequisites") or []), "unlocks": unlocks}
        if t.get("research_trigger"):
            e["trigger"] = trigger_of(t)
        else:
            if u.get("count") is not None:
                e["units"] = u["count"]
            elif u.get("count_formula"):
                e["count_formula"] = u["count_formula"]
            if t.get("max_level") == "infinite":
                e["infinite"] = True
            elif t.get("max_level") is not None:
                e["max_level"] = t["max_level"]
            e["time"] = u.get("time")
            e["packs"] = packs
        if other:
            e["effects"] = other
        techs[name] = e
    unlocked = {r for e in techs.values() for r in e["unlocks"]}
    disabled = sorted(r for r, v in (recipes or {}).items()
                      if v.get("enabled", True) is False and r not in unlocked)
    return {
        "source": f"wube/factorio-data {version}, mods {', '.join(mods)}; tools/dream_techs.py",
        "version": version,
        "mods": mods,
        "note": "time is seconds per unit at lab speed 1; packs are per unit; a tech with a "
                "trigger has no units. Recipes no tech unlocks are enabled from the start, "
                "except disabled_recipes (never available).",
        "techs": techs,
        "disabled_recipes": disabled,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("root", help="a factorio-data checkout")
    ap.add_argument("--version", default="2.0.77")
    ap.add_argument("--mods", default="space-age", choices=["space-age", "base"],
                    help="space-age brings elevated-rails, quality (and 2.1's recycler)")
    ap.add_argument("-o", "--out", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "fkcore", "data", "dream-techs.json"))
    a = ap.parse_args(argv)
    mods = ["base"] if a.mods == "base" else \
        ["base"] + [m for m in ("elevated-rails", "quality", "recycler", "space-age")
                    if os.path.isdir(os.path.join(a.root, m))]
    raw, recipes, warnings = load(a.root, mods)
    out = convert(raw, a.version, mods, recipes)
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
        fh.write("\n")
    n = len(out["techs"])
    trig = sum(1 for t in out["techs"].values() if "trigger" in t)
    print(f"{n} techs ({trig} trigger techs) -> {os.path.normpath(a.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
