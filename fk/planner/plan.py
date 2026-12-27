"""The plan file (K1-K5, K14-K16, K21).

    file    := item*                               # the file is one ( ) block (K2)
    item    := block | action | trigger | wait | end | from
    block   := '[' item* ']'                       # each item starts once the one before is done
             | '(' item* ')'                       # the items start together; done once all are
    action  := [NAME ':'] WORD args                # paste remove decon game save speed stop
                                                   # warn, and a view (K21): read walk compare
    trigger := 'on' NAME ['repeat' TIME] 'when' COND 'do' item
    wait    := 'when' COND | 'at' TIME | 'at' '+' TIME
    end     := 'end' TIME | 'end' '+' TIME         # K6
    from    := 'from' SAVE                         # K8

Every statement starts when the play does; no statement waits on the line above it, and the
only order is what blocks write (K1). A comma that ends a word separates statements as a newline
does; a ``(`` inside a condition belongs to the condition (K2). A plan has no stages: it is
actions and the conditions they wait on (K14). A wait that nothing waits on is refused before
anything runs, naming the line and what to write instead (K5).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["PlanError", "Block", "Action", "Trigger", "Wait", "Plan", "parse", "check",
           "ACTION_WORDS", "VIEW_WORDS", "ticks_of", "USAGE", "ON_WORDS", "split_on", "misfit",
           "dir_of", "names_of", "unknown_names", "check_names", "pastes_entity", "no_such",
           "PLACE_REFUSED"]

def _action_words():
    """The words an action may start with (K3, K21): the keys of ``fk.game.write.ACTIONS``, then
    ``save``, ``speed``, ``stop``, ``warn``."""
    try:
        from ..game.write import ACTIONS
        writes = tuple(ACTIONS)
    except ImportError:                                     # the game package is not importable
        writes = ("paste", "remove", "decon", "game")
    return writes + tuple(w for w in ("save", "speed", "stop", "warn") if w not in writes)


VIEW_WORDS = ("read", "walk", "compare")                                                        # K21
ACTION_WORDS = _action_words()                                                                  # K3

#: the action words that take ``on SURFACE`` (K26): writes and views of a place, not the force's
#: research, the game's time, a generic call (its own Lua names its surface) or the play's words
ON_WORDS = ("paste", "remove", "decon", "turn", "recipe", "request", "wire", "cut",
            "upgrade", "carry", "read", "walk", "compare")

#: each action with its words as a player writes them, and the fewest words it takes after its
#: own (K29). An action of ``ON_WORDS`` may end with ``on SURFACE`` (K26). ``paste`` has two
#: forms, told apart by its first word (``pastes_entity``): a layout file, or one entity's name.
USAGE = {
    "paste": (1, "paste FILE [@X,Y] [ghosts] [force] [strict]  or  paste NAME @X,Y [DIR] [force]"),
    "remove": (1, "remove X0,Y0,X1,Y1  or  remove --dropped FILE [@X,Y] [--of NAME]"),
    "decon": (1, "decon X0,Y0,X1,Y1  or  decon --dropped FILE [@X,Y] [--of NAME]"),
    "game": (1, "game LUA  or  game --file NAME [WORD ...]"),
    "turn": (3, "turn @X,Y NAME DIR"),
    "recipe": (3, "recipe @X,Y MACHINE RECIPE"),
    "request": (2, "request @X,Y NAME [ITEM=COUNT ...]"),
    "wire": (5, "wire @X,Y NAME @X,Y NAME red|green|copper"),
    "cut": (5, "cut @X,Y NAME @X,Y NAME red|green|copper"),
    "upgrade": (3, "upgrade @X,Y NAME TO"),
    "research": (1, "research TECH [TECH ...]"),
    "carry": (4, "carry ITEM COUNT in|out @X,Y [--name ENTITY] [--inventory NAME] [--slot N]"),
    "save": (1, "save NAME"),
    "speed": (1, "speed FACTOR"),
    "warn": (1, 'warn "TEXT"'),
    "stop": (0, 'stop ["REASON"]'),
    "read": (0, "read [X0,Y0,X1,Y1]"),
    "walk": (1, "walk NET [X0,Y0,X1,Y1]"),
    "compare": (1, "compare FILE [@X,Y] [X0,Y0,X1,Y1]"),
}
#: where each action's words hold a cell (``@X,Y``) that it cannot do without (``paste``: the
#: paste of one entity; a layout's paste takes its cell or stands at 0,0)
_CELLS = {"paste": (1,), "turn": (0,), "recipe": (0,), "request": (0,), "upgrade": (0,),
          "wire": (0, 2), "cut": (0, 2), "carry": (3,)}
_FORCE_WORDS = ("force", "--force")
#: the words a layout's paste takes after its cell
_PASTE_WORDS = ("ghosts", "strict") + _FORCE_WORDS

#: ``place`` is no action word: what is wrong, and the form to write (X12)
PLACE_REFUSED = ("place is done in a design; in the game an entity is pasted",
                 "paste NAME @X,Y [DIR]")
_CELL = re.compile(r"@-?\d+,-?\d+")

#: the word of an action that is an area: what stands there is acted on or read
_AREAS = {"remove": 0, "decon": 0, "read": 0, "walk": 1, "compare": 1}

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*")
_ON_FORM = "on NAME [repeat TIME] when CONDITION do ACTION"


class PlanError(ValueError):
    """A plan that is refused before anything runs: carries the line and what to write."""

    def __init__(self, line, msg, advice=""):
        super().__init__(f"line {line}: {msg}" + (f" (write: {advice})" if advice else ""))
        self.line, self.msg, self.advice = line, msg, advice


@dataclass(frozen=True)
class Block:
    kind: str                       # "seq" for [ ], "par" for ( )
    items: tuple
    line: int = 0


@dataclass(frozen=True)
class Action:
    word: str
    args: tuple                     # the words after it, as written
    name: str | None = None         # K16
    line: int = 0
    text: str = ""                  # the statement's words as written


@dataclass(frozen=True)
class Trigger:
    name: str
    cond: object                    # fk.planner.conditions.Cond
    do: object                      # an item
    repeat: int | None = None       # ticks
    line: int = 0
    text: str = ""


@dataclass(frozen=True)
class Wait:
    kind: str                       # "when" | "at" | "at+"
    cond: object = None
    ticks: int | None = None
    line: int = 0
    text: str = ""


@dataclass(frozen=True)
class Plan:
    body: Block                     # the file as one ( ) block
    end: tuple | None = None        # ("at" | "at+", ticks) (K6)
    start: str | None = None        # the `from` line's save (K8)
    text: str = ""


def ticks_of(text: str) -> int:
    """``8h``, ``90m``, ``10s``, ``1h30m`` -> game ticks (60 a second)."""
    total, pos = 0, 0
    for m in re.finditer(r"(\d+(?:\.\d+)?)([hms])", text):
        if m.start() != pos:
            break
        total += float(m.group(1)) * {"h": 216000, "m": 3600, "s": 60}[m.group(2)]
        pos = m.end()
    if pos != len(text) or not text:
        raise ValueError(f"a time is like 8h, 90m, 10s or 1h30m, got {text!r}")
    return int(total)


def split_on(word: str, args) -> tuple:
    """(the action's words without ``on SURFACE``, SURFACE or None) (K26)."""
    args = list(args)
    if word in ON_WORDS and "on" in args[:-1]:
        i = len(args) - 1 - args[::-1].index("on")
        if i < len(args) - 1:
            return args[:i] + args[i + 2:], args[i + 1]
    return args, None


def dir_of(word) -> int:
    """A direction as an action reads it (K30): ``N``, ``E``, ``S``, ``W`` (and the points
    between, ``NNE`` ... ``NNW``) as a layout writes them, or the game's number (``0``, ``4``,
    ``8``, ``12``)."""
    from ..layout.text import DIR_NAMES
    w = str(word).upper()
    if w in DIR_NAMES:
        return DIR_NAMES.index(w)
    try:
        d = int(w)
    except ValueError:
        d = -1
    if not 0 <= d < 16:
        raise ValueError(f"a direction is N, E, S or W (or 0, 4, 8, 12), got {word!r}")
    return d


def pastes_entity(args) -> bool:
    """Whether a ``paste`` with these words is the paste of one entity (X12) and not of a layout:
    a layout file is written with its extension (it holds a ``.``, as ``makers.fkp``), and an
    entity's name never holds one."""
    args = list(args)
    return bool(args) and "." not in str(args[0])


def _own_words(word: str, args) -> list:
    """An action's words as its call reads them: without ``on SURFACE`` and, for the paste of
    one entity, the ``force`` word."""
    args = split_on(word, args)[0]
    if word == "paste" and pastes_entity(args):
        args = [a for a in args if a not in _FORCE_WORDS]
    return args


def misfit(word: str, args) -> tuple | None:
    """Why an action's words do not fit it, as ``(what is wrong, the action with its words)``,
    or None (K29, K30): fewer words than the action takes, a word that is no cell where it
    takes one, a word that is no area where it takes one, a word that is no direction where it
    takes one. ``place`` is no action word and is answered with the paste to write (X12)."""
    # TEST: K29 tests/test_runner_pass_plan.py each action short of its words is refused
    if word == "place":
        return PLACE_REFUSED
    if word not in USAGE:
        return None
    least, usage = USAGE[word]
    own = _own_words(word, args)
    dropped = word in ("remove", "decon") and own[:1] == ["--dropped"]
    filed = word == "game" and own[:1] == ["--file"]
    entity = word == "paste" and pastes_entity(own)
    if dropped or filed or entity:
        least = 2
    if len(own) < least:
        n = len(own)
        return (f"{word} takes {least} word{'s' if least != 1 else ''} at least, got {n}",
                usage)
    if dropped or (word == "paste" and not entity):
        why = _no_place(word, own[2:] if dropped else own[1:], dropped)
        return (why, usage) if why else None
    for k in _CELLS.get(word, ()):
        if not _CELL.fullmatch(own[k]):
            return (f"{word}: a cell is written @X,Y, got {own[k]!r}", usage)
    if word in _AREAS:
        k = _AREAS[word]
        if word == "compare" and own[k:] and own[k].startswith("@"):
            if not _CELL.fullmatch(own[k]):
                return (f"compare: a cell is written @X,Y, got {own[k]!r}", usage)
            k += 1
        if own[k:]:
            why = _no_area(own[k])
            if why:
                return (f"{word}: {why}", usage)
        # the words after it would be passed over, and everything in the area taken
        if word in ("remove", "decon") and own[k + 1:]:
            return (f"{word} takes all that stands in its area: {own[k + 1]!r} after it has no "
                    "meaning", usage)
    if word in ("paste", "turn") and len(own) > 2:
        try:
            dir_of(own[2])
        except ValueError as exc:
            return (f"{word}: {exc}", usage)
    return None


def _no_place(word: str, rest, dropped: bool) -> str | None:
    """What is wrong with the words after an action's layout file, or None: its cell comes
    first, as ``@X,Y``, then the words the action knows. Any other word would be passed over: a
    cell with no ``@`` would put the layout at 0,0."""
    rest = list(rest)
    if rest and _CELL.fullmatch(rest[0]):
        rest.pop(0)
    if dropped:
        if rest[:1] == ["--of"] and len(rest) > 1:
            rest = rest[2:]
    else:
        rest = [w for w in rest if w not in _PASTE_WORDS]
    if not rest:
        return None
    got = rest[0]
    if _CELL.fullmatch(got):
        return f"{word}: the cell comes right after the file, got {got!r} later"
    if got.startswith("@") or "," in got:
        return f"{word}: a cell is written @X,Y, got {got!r}"
    return f"{word}: {got!r} after the file has no meaning"


def _no_area(text: str) -> str | None:
    """What is wrong with a word that should be an area, or None."""
    from ..geom import cells
    try:
        cells.area(text)
    except ValueError as exc:
        c = str(text).lstrip("@")
        one = f"; the one cell is {c},{c}" if _CELL.fullmatch("@" + c) else ""
        return f"{exc}{one}"
    return None


def names_of(word: str, args) -> tuple:
    """The game's names an action's words hold (K31), as ``(kind, name)`` rows: ``entity``,
    ``item``, ``recipe`` or ``technology``. A quality (``iron-plate@rare``) and a wire end's
    connector (``decider-combinator.out``) are not part of the name. A technology may be
    written without its level (K35): ``mining-productivity`` for ``mining-productivity-1`` and
    on."""
    own = _own_words(word, args)

    def base(name):
        return str(name).partition("@")[0]

    def at(k):
        return own[k] if len(own) > k else None
    rows = []
    if word == "paste":
        rows = [("entity", at(0))] if pastes_entity(own) else []
    elif word == "turn":
        rows = [("entity", at(1))]
    elif word == "recipe":
        rows = [("entity", at(1)), ("recipe", at(2))]
    elif word == "request":
        rows = [("entity", at(1))] + [("item", w.partition("=")[0]) for w in own[2:]]
    elif word == "upgrade":
        rows = [("entity", at(1)), ("entity", at(2))]
    elif word in ("wire", "cut"):
        rows = [("entity", (at(k) or "").partition(".")[0] or None) for k in (1, 3)]
    elif word == "research":
        rows = [("technology", w) for w in own]
    elif word == "carry":
        rows = [("item", at(0))]
        if "--name" in own[:-1]:
            rows.append(("entity", own[own.index("--name") + 1]))
    return tuple((kind, base(n)) for kind, n in rows if n)


def unknown_names(word: str, args, catalog=None) -> tuple:
    """The names of an action's words that the game does not have (K31), in the words' order."""
    # TEST: K31 tests/test_runner_pass_plan.py a name the game does not have is refused
    rows = names_of(word, args)
    if not rows:
        return ()
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.shared()
    techs = None
    out = []
    for kind, name in rows:
        if kind == "entity":
            ok = catalog.has_entity(name)
        elif kind == "item":
            ok = catalog.is_item(name)
        elif kind == "recipe":
            ok = catalog.has_recipe(name)
        else:
            if techs is None:
                from ..facts import research
                techs = research.technologies()
            ok = name in techs or f"{name}-1" in techs       # K35: a name without its level
        if not ok and name not in out:
            out.append(name)
    return tuple(out)


def no_such(word: str, args, name: str) -> str:
    """What is said of a name the game does not have (K31). A ``paste`` whose first word holds
    no ``.`` is read as the paste of one entity, so a layout file written without its extension
    is answered with that."""
    text = f"nothing in the game is named {name!r}"
    if word == "paste" and pastes_entity(_own_words(word, args)):
        text += f" (a layout file is written with its extension, as {name}.fkp)"
    return text


def _time(word, line, what):
    try:
        return ticks_of(word)
    except ValueError as e:
        raise PlanError(line, f"{what}: {e}") from None


# -- lexing ---------------------------------------------------------------------------------------
def _lex(text):
    """Plan text -> tokens ``(kind, value, line)``. Kinds: ``w`` a word, ``[ ] ( )`` brackets,
    ``,`` a separating comma (one that ends a word or stands alone; ``@0,0`` keeps its comma),
    ``nl``. ``#`` starts a comment; text in double quotes is one word."""
    toks = []
    for i, raw in enumerate(text.splitlines(), 1):
        n, k = len(raw), 0
        while k < n:
            c = raw[k]
            if c == "#":
                break
            if c in " \t\r":
                k += 1
            elif c in "[]()":
                toks.append((c, c, i))
                k += 1
            elif c == ",":
                toks.append((",", ",", i))
                k += 1
            else:
                j = k
                while j < n:
                    d = raw[j]
                    if d == '"':
                        e = raw.find('"', j + 1)
                        if e < 0:
                            raise PlanError(i, "a quote is never closed")
                        j = e + 1
                        continue
                    if d in " \t\r[]()#":
                        break
                    if d == "," and (j + 1 >= n or raw[j + 1] in " \t\r[]()#,"):
                        break
                    j += 1
                word, before = raw[k:j], toks[-1] if toks else ("nl", "", 0)
                toks.append(("w", word, i))
                k = j
                if word == "game" and (before[0] != "w" or before[1].endswith(":") or before[1] == "do"):
                    j = _lua_end(raw, k)
                    if raw[k:j].strip() and not raw[k:j].lstrip().startswith("--file"):
                        toks.append(("w", raw[k:j].strip(), i))     # its Lua, as written
                        k = j
        toks.append(("nl", "", i))
    return toks


def _lua_end(raw, k):
    """Where the Lua of a ``game`` action that starts at ``raw[k]`` ends: at the end of the line, a
    comment, a bracket that closes a block of the plan, or a comma that ends the statement. A
    bracket, comma or ``#`` inside the Lua's own brackets or quotes is the Lua's."""
    depth, j = 0, k
    while j < len(raw):
        c = raw[j]
        if c in "\"'":
            e = j + 1
            while e < len(raw) and raw[e] != c:
                e += 2 if raw[e] == "\\" else 1
            if e >= len(raw):
                return len(raw)
            j = e
        elif c in "[({":
            depth += 1
        elif c in "])}":
            if depth == 0:
                return j
            depth -= 1
        elif depth == 0 and (c == "#" and raw[j - 1] in " \t" and raw[j + 1:j + 2] in ("", " ", "\t")
                             or c == "," and raw[j + 1:j + 2] in ("", " ", "\t")):
            return j
        j += 1
    return j


class _Parser:
    def __init__(self, text):
        self.toks = _lex(text)
        self.pos = 0
        self.names = {}
        self.start = None
        self.end = None
        self.seen_item = False

    def peek(self):
        return self.toks[self.pos] if self.pos < len(self.toks) else ("eof", "", 0)

    def skip_seps(self):
        while self.peek()[0] in ("nl", ","):
            self.pos += 1

    def items(self, closer, line):
        """Items up to ``closer`` (None: the end of the file)."""
        out = []
        top = closer is None
        while True:
            self.skip_seps()
            kind, _v, ln = self.peek()
            if kind == "eof":
                if closer:
                    raise PlanError(line, f"the `{'[' if closer == ']' else '('}` here is never "
                                    "closed")
                return out
            if kind in ("]", ")"):
                if kind == closer:
                    self.pos += 1
                    return out
                if closer is None:
                    raise PlanError(ln, f"`{kind}` closes no block")
                raise PlanError(ln, f"`{kind}` closes the `{'[' if closer == ']' else '('}` of "
                                f"line {line}")
            item = self.item(top)
            if item is not None:
                out.append(item)

    def item(self, top=False):
        self.skip_seps()
        kind, _v, ln = self.peek()
        if kind in ("[", "("):
            self.pos += 1
            closer = "]" if kind == "[" else ")"
            self.seen_item = True
            return Block("seq" if kind == "[" else "par", tuple(self.items(closer, ln)), ln)
        if kind in ("]", ")", "eof"):
            raise PlanError(ln, "an item is expected here")
        words, depth, line = [], 0, ln
        while True:
            kind, v, ln = self.peek()
            if kind == "w":
                words.append(v)
                self.pos += 1
                if words[0] == "on" and v == "do" and depth == 0 and len(words) > 1:
                    break
            elif kind == "(":
                depth += 1
                words.append("(")
                self.pos += 1
            elif kind == ")":
                if depth == 0:
                    break
                depth -= 1
                words.append(")")
                self.pos += 1
            elif kind == "nl":
                if depth == 0:
                    break
                self.pos += 1
            elif kind == ",":
                if depth == 0:
                    break
                self.pos += 1
            elif kind == "[":
                raise PlanError(ln, "a `[` here opens a block, and a block starts a statement "
                                "(after `do` it is the trigger's item)")
            else:
                break
        if not words:
            raise PlanError(line, "an item is expected here")
        if depth:
            raise PlanError(line, "a `(` of a condition is never closed")
        return self.statement(words, line, top)

    def statement(self, words, line, top):
        verb = words[0]
        if verb in ("from", "end"):
            if not top:
                raise PlanError(line, f"{verb} goes at the top of the plan, not in a block")
            if len(words) != 2:
                raise PlanError(line, f"{verb} takes 1 argument, got {len(words) - 1}")
            if verb == "from":
                if self.seen_item or self.end:
                    raise PlanError(line, "from goes first")
                if self.start is not None:
                    raise PlanError(line, "a plan has one from line")
                self.start = words[1]
            else:
                if self.end is not None:
                    raise PlanError(line, "a plan has one end line")
                w = words[1]
                self.end = ("at+", _time(w[1:], line, "end")) if w.startswith("+") else \
                    ("at", _time(w, line, "end"))
            return None
        self.seen_item = True
        text = " ".join(words)
        if verb == "run":
            raise PlanError(line, "run is not a plan line", f"at +{' '.join(words[1:])} in a "
                            "[ ] block, before what it holds")
        if verb == "on":
            return self.trigger(words, line)
        if verb == "when":
            if "by" in words:
                raise PlanError(line, "a when waits until its condition holds, with no `by`",
                                "the deadline in the condition: when ghosts <= 30 or time >= 46m")
            if len(words) < 2:
                raise PlanError(line, "when takes a condition", "when made iron-plate >= 100")
            from .conditions import parse_cond
            return Wait("when", _cond(words[1:], line), None, line, text)
        if verb == "at":
            if len(words) != 2:
                raise PlanError(line, f"at takes 1 argument, got {len(words) - 1}",
                                "at 10m  or  at +3m")
            w = words[1]
            if w.startswith("+"):
                return Wait("at+", None, _time(w[1:], line, "at"), line, text)
            return Wait("at", None, _time(w, line, "at"), line, text)
        name = None
        if verb.endswith(":") and len(verb) > 1 and _NAME.fullmatch(verb[:-1]):
            if len(words) < 2:
                raise PlanError(line, f"{verb} names an action: {verb} paste FILE @X,Y")
            name, words = verb[:-1], words[1:]
            verb = words[0]
            self.claim(name, line)
        if verb == "place":                         # X12: no action word; the paste to write
            raise PlanError(line, *PLACE_REFUSED)
        if verb in ACTION_WORDS or verb in VIEW_WORDS:
            return self.action(name, verb, words[1:], line, " ".join(words))
        raise PlanError(line, f"{verb}: a plan line is an action ({', '.join(ACTION_WORDS)}), "
                        f"a view ({', '.join(VIEW_WORDS)}), `on`, `when`, `at`, `end` or `from`, "
                        "or a block")

    def claim(self, name, line):
        if name in self.names:
            raise PlanError(line, f"the name {name} is already used on line {self.names[name]}")
        self.names[name] = line

    def action(self, name, verb, args, line, text):
        if verb == "paste" and not args:
            raise PlanError(line, "paste takes a layout file, or an entity's name and a cell "
                            "(X12)", USAGE["paste"][1])
        if verb == "warn" and not args:
            raise PlanError(line, "warn takes its text", 'warn "TEXT"')
        if verb in ("save", "speed") and len(args) != 1:
            raise PlanError(line, f"{verb} takes 1 argument, got {len(args)}")
        if verb in ("game", "remove", "decon", "walk", "compare") and not args:
            raise PlanError(line, f"{verb} takes arguments")
        if verb == "stop" and len(args) > 1:
            raise PlanError(line, 'stop takes at most a reason in quotes: stop "REASON"')
        bad = misfit(verb, args)                    # K29, K30
        if bad:
            raise PlanError(line, bad[0], bad[1])
        return Action(verb, tuple(args), name, line, text)

    def trigger(self, words, line):
        if "do" not in words:
            raise PlanError(line, "an `on` line ends in `do` and the item it does", _ON_FORM)
        rest = words[1:words.index("do")]
        if not rest or not _NAME.fullmatch(rest[0]) or rest[0] in ("repeat", "when", "do"):
            raise PlanError(line, "an `on` line starts with the trigger's name", _ON_FORM)
        name, rest, repeat = rest[0], rest[1:], None
        if rest and rest[0] == "repeat":
            if len(rest) < 2:
                raise PlanError(line, "repeat takes a time", _ON_FORM)
            w = rest[1][1:] if rest[1].startswith("+") else rest[1]
            repeat = _time(w, line, "repeat")
            if repeat <= 0:
                raise PlanError(line, "repeat takes a time above 0")
            rest = rest[2:]
        if not rest or rest[0] != "when" or len(rest) < 2:
            raise PlanError(line, "an `on` line waits on a condition", _ON_FORM)
        cond = _cond(rest[1:], line)
        self.claim(name, line)
        body = self.item()
        return Trigger(name, cond, body, repeat, line, " ".join(words) + " ...")


def _cond(words, line):
    from .conditions import parse_cond
    try:
        cond, pos = parse_cond(list(words), 0)
    except ValueError as e:
        raise PlanError(line, str(e)) from None
    if pos != len(words):
        raise PlanError(line, f"the condition ends before `{words[pos]}`",
                        "tests joined by and / or, in ( ) where they mix")
    return cond


def parse(text: str) -> Plan:
    """Plan text -> ``Plan``. Calls :func:`check`."""
    p = _Parser(text)
    items = p.items(None, 0)
    plan = Plan(Block("par", tuple(items), 0), p.end, p.start, text)
    check(plan)
    _named_tests(plan.body, p.names)
    return plan


def _named_tests(item, names):
    """Refuse a ``done NAME`` or ``built NAME`` test whose NAME no action of the plan has: it would
    wait for ever (a technology is tested with ``research``)."""
    from .conditions import tests_of
    cond = getattr(item, "cond", None)
    if cond is not None:
        for t in tests_of(cond):
            kind, _, name = t.subject.partition(" ")
            if kind in ("done", "built") and name not in names:
                raise PlanError(
                    item.line, f"{kind} {name}: no action of the plan is named {name}, so this "
                    "would wait for ever",
                    f"research {name} for a technology, or name an action: {name}: paste FILE @X,Y")
    if isinstance(item, Block):
        for x in item.items:
            _named_tests(x, names)
    elif isinstance(item, Trigger):
        _named_tests(item.do, names)


def _held(path):
    """Whether something waits for the item at the end of ``path`` (the chain of (parent, index)
    from the item up): a later item of a ``[ ]`` block it is in, directly or through the blocks
    between. A trigger's own item is not waited on (a trigger is done when it acts, K3)."""
    for parent, index in path:
        if isinstance(parent, Trigger):
            return False
        if isinstance(parent, Block) and parent.kind == "seq" and index < len(parent.items) - 1:
            return True
    return False


def _waits(item, path, out):
    if isinstance(item, Wait):
        if not _held(path):
            out.append(item)
    elif isinstance(item, Block):
        for k, x in enumerate(item.items):
            _waits(x, [(item, k)] + path, out)
    elif isinstance(item, Trigger):
        _waits(item.do, [(item, 0)] + path, out)


def check(plan: Plan):
    """Refuse a wait that nothing waits on (K5): one not followed by an item in a ``[ ]`` block,
    directly or through the blocks between. Raises ``PlanError`` with the line and what to write
    instead."""
    out: list = []
    _waits(plan.body, [], out)
    if out:
        w = out[0]
        raise PlanError(
            w.line, f"`{w.text}` is a wait, and nothing waits on it: every statement of a plan "
            "starts when the play does, and a wait holds only what follows it in a [ ] block",
            f"[ {w.text}, ACTION ] with what it holds after it; where the play ends is an "
            "`end TIME` line")


def _actions(item):
    if isinstance(item, Action):
        yield item
    elif isinstance(item, Block):
        for x in item.items:
            yield from _actions(x)
    elif isinstance(item, Trigger):
        yield from _actions(item.do)


def check_names(plan: Plan, catalog=None):
    """Refuse a plan one of whose actions names an entity, item, recipe or technology the game
    does not have (K31), before anything runs: ``PlanError`` with the line and the name."""
    for a in _actions(plan.body):
        bad = unknown_names(a.word, a.args, catalog)
        if bad:
            raise PlanError(a.line, no_such(a.word, a.args, bad[0]))


# TEST: K1 two statements on following lines start together
# TEST: K14 a plan with no blocks is every action at once
# TEST: K15 paste takes a layout a compile wrote
# TEST: K2 [ ] and ( ) nest; an empty block is done at once; a comma separates statements
# TEST: K5 a bare `when` at the top level is refused with the [ ] form to write
