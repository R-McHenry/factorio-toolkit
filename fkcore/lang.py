"""fkcore.lang: tokenizer and parser for V1 factory source (.fk). Grammar: CORE.md "`.fk`".

    file    := (import | module | kind | 'size' WxH | stmt)*   # the top level is the factory body
    import  := 'import' Name (',' Name)* 'from' STRING     # a module or a kind of that file
    kind    := 'kind' Name '=' Kind ('<' param (',' param)* '>')?   # a name with defaults (2.1)
    tiers   := 'tiers' Name ':' word (',' word)*        # what machine=auto may pick (2.1)
    module  := 'module' Name ('<' mparam (',' mparam)* '>')? 'buffer'? (frame)? 'buffer'?
               '{' stmt* '}'                            # buffer: before or after the frame, once
    frame   := 'size' WxH | 'box' '(' num ',' num ')' '(' num ',' num ')'   # a closed pair of cells
             | 'shape' ('(' num ',' num ')')+          # a closed polygon (41-hull; 5.1: any quadrant)
    mparam  := name ('=' value)?                          # no default: required (2.1)
    stmt    := inst | net | lanes | bundle | assert | cover | signal | wire | behave | expect | set
             | port | copper | settings
    port    := 'port' name ':' ('in' | 'out' | 'inout') items ('|' items)?
               '@' (side lane? | '(' num ',' num ',' side lane? ')')   # the edge of a cell
    inst    := name '=' Kind ('<' param (',' param)* '>')? hint* place ('when' cond)?
    place   := 'size' WxH | 'gap' num | 'retired' | 'temporary' [until ...] | hint   # its own line
    hint    := '@' '(' num ',' num (',' 'rot' num)? ')' | '@' 'patch' '(' word | STRING ')'
    net     := 'net' 'each'? name ('items' item (',' item)*)? ('width' (num | 'auto' | 'off'))?
               ('lane' ('L' | 'R'))? (('reach' | 'balance') ('belt' | 'lane')?)? 'any'?
               ('straight' | 'hold' | 'accept' rung+)* 'split'?
               ('limited' STRING?)? ':' refs ('->' refs)+ ('when' cond)? branch*
    settings := ('settings' | 'ladder') (name (',' name)*)? ':' <the rest of the line: fkcore.settingwords>
    branch  := name '.' name ('->' refs)+    # on a line of its own: one way out of a piece (3.0)
    lanes   := 'lanes' name '|' name    # two nets share every belt: left lane | right lane
    bundle  := 'bundle' name ':' name (',' name)*    # nets routed as one ribbon, in order (2.1)
    refs    := ref (',' ref)*          ref := name index? ('.' name index?)* ('.' '*')?
    index   := '[' (int | '*') ']'    # a Stack's cell k, [-1] the last, [*] every one (2.1)
    assert  := 'assert' ref '.rate' op number '/' ('s' | 'min' | 'h')
    cover   := ('power' | 'robots') name ':' 'cover' ('all' | refs) (',' param)*
    copper  := 'copper' name ':' ref '->' ref     # two power domains, or a domain and a power
                                                  # switch's side (X.left, X.right) (2.1)
    param   := name '=' value | name | raw              # a bare name is a flag (Chest<provider>)
    value   := number ('/' unit)? | word ('|' word)* | STRING | 'auto' (number '..' number)?
    word    := WORD | '$' name ('[' num ']')?               # $p: a module parameter (2.1)
    raw     := ('cb' | 'bp') '.' word '=' rawval        # a blueprint field as the game names it (2.1)
    rawval  := number | STRING | 'true' | 'false' | word
             | '{' (key ':' rawval (',' key ':' rawval)*)? '}' | '[' (rawval (',' rawval)*)? ']'
    key     := word | STRING
    signal  := 'signal' name ('=' word)?                # pinned to a game signal, or auto
    wire    := 'wire' name ('red' | 'green') ':' refs ('->' refs)?
    cond    := operand op (operand | number)       op := '<' | '>' | '<=' | '>=' | '=' | '==' | '!='
    operand := name ('.' word)+                         # the last word is the signal
    behave  := 'behave' name 'on' name '{' line* '}'    # state | require | expect | cycle | fails
    expect  := 'expect' <the rest of the line>
    set     := 'set' name ('.' ('out' | 'in'))? ('->' name)? ':' prop (',' prop)*
    prop    := name '=' <the rest up to a comma> | raw

The tokenizer is the one in C:\\fk-lead\\repo\\fkc\\lang.py (d6018d3), with ``*`` added for ``X.*``.
Words may contain dashes (item names); instance, module and net names may not. Every node keeps its
source line. ``n=auto`` (1.6) is a row count the build's ``size`` step chooses (``fkcore.size``):
an :class:`Auto`, ``auto LO..HI`` within those bounds. ``limited`` on a net (1.7, Rory 2026-10-21)
says the source limits what each maker puts on it: it silences the mixed-belt advice (``CLOG``)
and implements no limit. 2.1: ``limited "..."`` says what limits it (``Net.why``), a convention of
the source that ``fk explain`` and the report show where ``CLOG`` would have been; nothing checks
it. ``module NAME buffer { ... }`` (2.1) marks a module as a buffer (``Module.buffer``): the model
takes what goes in at its ports as an unlimited sink and what comes out as an unlimited supply.
``lanes A | B`` (2.0, Rory 2026-10-21: a net is one lane, so two nets can
share a belt) says nets A and B share every belt they are on, A on the left lane and B on the
right looking downstream: the router lays them as one pair (``fkcore.pairs``). ``split`` on a net
(2.0.76) gives each of its items a lane of its own: elaboration makes it one net per item and pairs
them two to a belt, each loaded by its own inserter filtered to its item.

Modes (4.0.35, ``fkcore.balance``): ``reach belt`` (a plain net's own: every driver reaches every
consumer; on a wide net it asks that instead of a ribbon's relaxed reach), ``reach lane`` (both
lanes of every consumer's belt), ``balance belt`` (``balance`` alone: each driver's items on every
consumer's belt in one share) and ``balance lane`` (one share on every lane). ``Net.mode`` and
``Net.level`` hold them; they are judged, not laid, except through a ``Balancer`` piece in the
net's chain (``drivers -> bal -> consumers``).

Pins (5.0, PLAN-ROUTER D3 and D4): ``hold`` on a net (``Net.hold``) says its route is pinned: once
the net has a route in its net file (``out\\design\\<factory>\\nets``, where the carriers stay), every
build lays that route as it is, judges it and searches nothing for it (``fkcore.routestep``). The word
travels with the design; the carriers stay in the one file. ``straight`` (``Net.straight``) says
the net's belt has no turn: the search refuses turns for it, and the net fails where no straight
route fits.

Settings (5.0; ``fkcore.settingwords`` has the grammar; Rory 12-08: plain names, nothing climbs):
the router lays each net under the settings written for it, each with a mode, a weight and
``accept`` (a bottleneck there is the designer's choice): the hands (``far``, ``count``, an
inserter's name), ``ground`` and ``share``. A body's ``settings: far off, accept far`` line sets
them for that module (the file's own body: the whole factory); ``settings fe, mall: share off``
for the nets and module instances it names (``Module.ladders``; ``ladder`` is the older word for
the line). On a net's own line ``accept SETTING ...`` accepts a bottleneck on those settings
(``Net.rungs``). A net's design file can say the same in a ``# ladder:`` line, and the build
script for the whole build (``route --settings``); the later is laid over the earlier.

Ribbons (2.1, PLAN-2.1 "Bus routing: ribbons"): ``width N`` above 2 is a wide net, N lanes, so N/2
belts routed side by side as one ribbon (N even). ``bundle NAME: a, b, c`` routes the nets a, b
and c as one ribbon, belt k carrying the k-th; the nets of one ``net each`` are a ribbon too.

Ports (2.0.28, lane-level in 2.0.29; PLAN-MODULES): a module body may declare
``port NAME : in|out|inout ITEM[, ITEM][ | ITEM[, ITEM]] @SIDE[POS][L|R]``, and the definition may
give ``size WxH``. A port is **a lane**, not a belt: its identity is the belt end's tile, direction
and lane (L or R looking downstream, as ``fkcore.lanes`` names them), so one tile and direction can
hold two ports, and ``A | B`` declares that pair (left = A, right = B, as ``lanes A | B``). A module
with ports is **sealed**: the nets written in its body are local, its only endpoints for the rest of
the design are its ports, and a ref that reaches past them (``gears.gears`` from outside) is refused
at elaboration. A module without ports is exactly as before, which is what every existing ``.fk``
is. Inside the body a port is an ordinary net endpoint (``net fe: iron -> gears``); outside it is the
module's endpoint (``net fe: bus -> gears.iron``), so one net in the source is one net that meets
itself at the port. ``@SIDE`` is ``n``, ``e``, ``s`` or ``w`` of the module's frame; ``@w4`` pins the
tile along that edge and ``@w4L`` its lane (without them the build chooses, facing the port's
partner).

Kinds (2.1, PLAN-2.1 "B. kind"): ``kind NAME = KIND<params>`` at a file's top level names an
existing kind (a core kind such as ``Machine``, a module, or another kind) with some parameters
set. An instance's own parameters override the kind's, and the instance keeps its own name. The
everyday kinds (``Assembler``, ``Furnace``, ``ChemPlant``, ``Refinery``) are declared this way in
the prelude (a run's ``game/prelude.fk`` over the toolkit's ``fkcore/prelude.fk``), which every
file gets without an import (``fkcore.elaborate``); a file's own kind or module of the same name
wins over it.
``tiers NAME: E1, E2, ...`` (2.1, "C. tiers") lists the entities ``machine=auto`` may pick for an
instance of kind NAME (or of a kind built on it): one footprint, one energy, one set of fluid boxes,
which elaboration checks.

Module parameters (2.1, PLAN-2.1 "D. Module parameters"): ``module NAME<p, q=default> size WxH``
declares parameters, and ``$p`` in the body stands for p's value wherever a word may stand: an item
in a port, net or ``items`` list, a parameter value, a signal, and inside a quoted string. ``$p[k]``
picks item k of a list value (``a|b|c``); ``$p`` alone spreads a list where an item list goes. The
parser keeps ``$p`` and ``$p[k]`` as the strings ``"$p"`` and ``"$p[k]"`` (no word holds a ``$``),
and elaboration substitutes them per instance. A ``$`` where a name, a position or a size belongs
is refused here, as is a ``$`` outside a module that declares it. A module may not declare a
parameter a Stack takes itself (``RESERVED``).

The world design (2.0.43, PLAN-GLOBAL phase B): **a file's body is a module**, so
``import Outpost from "outpost.fk"`` needs no wrapping when ``outpost.fk`` declares no ``Outpost``
module; a top-level ``size WxH`` line is that body's frame. An instance line carries its placement
after the hints, on the same source line: ``size WxH`` (the frame of a sealed instance: what a plot
gets from its placement), ``gap N`` (tiles kept free around it for the root's routes), ``retired``
| ``temporary [until ...]`` (the lifecycles a surface ``place`` line has) and further ``@`` hints,
in any order. ``fkcore.root`` reads them into a surface's plot list.

Circuits (2.0, Rory 2026-10-21: "circuit wiring in the source, with all circuit and logic
conditions in the .fk code"; the draft is drafts\\reactor-1.1\\CIRCUITS-1.1.md): ``signal`` names a
game signal (``signal temp = signal-T``) or leaves it to the build; ``wire`` is a net of signals,
one colour; ``when`` gates a net (every inserter of its route) or enables a machine. A condition's
operand is ``W.S`` (signal S on wire W), ``network.S`` (the logistic network's count) or ``I.S``
(what instance I puts on a wire). ``behave`` and ``expect`` keep their lines as written, by line:
the tokenizer drops newlines, so a line is the tokens that share a line number. The circuit
meaning is ``fkcore.circuits``.

Raw settings (2.1, PLAN-2.1 "Circuits that reach any building"): ``cb.FIELD=VALUE`` writes one
field of an entity's control behaviour and ``bp.FIELD=VALUE`` any other blueprint field, named as
the game's blueprint names them, in a ``set`` line or as an instance's or a kind's parameter. A
value is JSON-ish: a number, a quoted string (no escapes; it can't hold a double quote), ``true``
or ``false``, a bare word (a string: ``signal-C``), an object ``{key: value, ...}`` (keys are words
or strings) or a list ``[value, ...]``. It is a :class:`Raw`. Pure, stdlib only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from . import quality as _quality
from . import settingwords as _words

__all__ = ["FkSyntaxError", "tokenize", "parse", "Ref", "Inst", "Net", "Lanes", "Assert", "Cover",
           "Module", "Port", "File", "Auto", "AUTO_TOP", "Signal", "Wire", "Cond", "Operand",
           "Behave", "Expect", "Props", "COMPARATORS", "Kind", "Tiers", "MParam", "RESERVED", "Raw",
           "RAW_PREFIXES", "is_raw", "Copper"]


class FkSyntaxError(Exception):
    def __init__(self, path, line, msg):
        super().__init__(f"{path}:{line}: {msg}")
        self.path, self.line, self.msg = path, line, msg


#: 4.1: a word may end in ``@QUALITY`` (``iron-plate@rare``, ``recipe=iron-gear-wheel@rare``,
#: ``entity=assembling-machine-3@legendary``), written with no space: quality is part of an item's
#: identity (``fkcore.quality``)
_TOKEN = re.compile(r"""
    (?P<ws>[ \t\r]+) | (?P<nl>\n) | (?P<comment>\#[^\n]*)
  | (?P<string>"[^"\n]*")
  | (?P<dim>\d+x\d+)(?![A-Za-z0-9_])
  | (?P<num>-?\d+(?:\.\d+)?(?![A-Za-z_\-]))
  | (?P<param>\$[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>->|>=|<=|==|!=|[{}()\[\]<>,:=|@./*])
  | (?P<word>[A-Za-z_](?:[A-Za-z0-9_]|-(?!>))*(?:@(?:%s)(?![A-Za-z0-9_\-]))?)
""" % "|".join(sorted(_quality.names(), key=len, reverse=True)), re.X)

_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_UNITS = {"s": 1.0, "min": 60.0, "h": 3600.0}

def cell_hint(x, y, rot):
    """``@(x, y, rot r)`` names the origin cell, and the turn is about that cell
    (SPEC.md part 2). A placement about an origin cell -> the same placement as the layout code holds it, a turn
    about a grid corner: the corner the cell's own top-left corner lands on. A quarter turn about
    the middle of cell (x, y) is one about the corner (x + 1, y), and so on round."""
    dx, dy = ((0, 0), (1, 0), (1, 1), (0, 1))[int(rot) % 4]
    return x + dx, y + dy, rot


def hint_cell(x, y, rot):
    """The inverse of ``cell_hint``: the origin cell to write for a placement the layout code
    holds."""
    dx, dy = ((0, 0), (1, 0), (1, 1), (0, 1))[int(rot) % 4]
    return x - dx, y - dy, rot
_COVER_KINDS = ("power", "robots")
_COLOURS = ("red", "green")
#: a condition's comparators as written in the source (``==`` is ``=``)
COMPARATORS = ("<", ">", "<=", ">=", "=", "!=")
_BEHAVE = ("state", "require", "expect", "cycle", "fails")
#: the top of a plain ``n=auto``: a bound that never stops a real design, only a runaway one
AUTO_TOP = 100
#: 2.1: the parameters a Stack takes itself (and every instance's duty and dnp), so no module may
#: declare one: a Stack passes every other parameter on to its cells
RESERVED = ("cell", "n", "head", "built", "duty", "dnp")
_WHERE = ("a parameter stands for an item, a value or a signal, never a name, a position or a "
          "size")


@dataclass
class Tok:
    kind: str
    text: str
    line: int


def tokenize(text, path="<fk>"):
    toks, line, pos = [], 1, 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise FkSyntaxError(path, line, f"unexpected character {text[pos]!r}")
        kind = m.lastgroup
        if kind == "nl":
            line += 1
        elif kind not in ("ws", "comment"):
            text_ = m.group()
            if kind == "word" and _quality.SEP in text_:
                text_ = _quality.canon(text_)        # 4.1: iron-plate@normal is iron-plate
            toks.append(Tok(kind, text_, line))
        pos = m.end()
    toks.append(Tok("eof", "", line))
    return toks


# -- AST ------------------------------------------------------------------------------------------
#: the two kinds of raw setting (2.1): a control behaviour field, any other blueprint field
RAW_PREFIXES = ("cb", "bp")


def is_raw(key):
    """``cb.FIELD`` or ``bp.FIELD``: a raw setting's key."""
    return isinstance(key, str) and key.partition(".")[0] in RAW_PREFIXES and "." in key


@dataclass(frozen=True)
class Raw:
    """A raw setting's value as written (2.1): None, a bool, a number, a string, a list or a dict
    of them. ``str()`` is its compact JSON."""
    value: object

    def __str__(self):
        import json
        return json.dumps(self.value, separators=(",", ":"), ensure_ascii=True)

    def __hash__(self):
        return hash(str(self))


@dataclass(frozen=True)
class Auto:
    """``n=auto`` or ``n=auto LO..HI``: a count the build's ``size`` step chooses, the fewest
    machines that meet the targets, the asserts and what the row's consumers ask."""
    lo: int = 1
    hi: int | None = None          # None: AUTO_TOP

    @property
    def top(self):
        return AUTO_TOP if self.hi is None else self.hi

    def __str__(self):
        return "auto" if self.hi is None and self.lo == 1 else f"auto {self.lo}..{self.top}"


@dataclass
class Ref:
    parts: list          # ["mall", "belts"]
    star: bool           # X.* : X's free endpoints
    line: int
    #: SPEC A5, A6: what the designer wrote on this end of a net (`gears rate=2/s`,
    #: `mall intermittent`): the figure of each end the ref names, items a second; or connected
    #: and owed no rate
    rate: float | None = None
    intermittent: bool = False

    def __str__(self):
        out = ""
        for p in self.parts:
            out += p if p.startswith("[") else ("." if out else "") + p
        return out + (".*" if self.star else "")


def is_index(part):
    """A ref part that is a Stack's cell index (2.1): ``[2]``, ``[-1]`` or ``[*]``."""
    return part.startswith("[")


@dataclass
class Operand:
    """``W.S``, ``network.S`` or ``I.S``: ``source`` is everything before the last dot."""
    source: list         # ["fuel_ctl"], ["network"], ["iron", "box"]
    signal: str          # "temp", "signal-T", "iron-plate"

    def __str__(self):
        return ".".join(self.source + [self.signal])


@dataclass
class Cond:
    left: Operand
    op: str              # one of COMPARATORS
    right: object        # Operand or a number
    line: int

    def __str__(self):
        return f"{self.left} {self.op} {self.right}"


@dataclass
class Inst:
    name: str
    kind: str
    params: dict
    hints: dict
    line: int
    when: Cond | None = None   # the machine's own enable condition
    conns: list | None = None  # [(name, Ref, kind)]: a Bus's connection list, in port order
    size: tuple | None = None  # a module instance's frame from its own line (2.0.43): (W, H)
    gap: int = 0               # tiles kept free around it, for the root's routes (2.0.43)
    lifecycle: str | None = None   # "retired" | "temporary ..." on the instance line (2.0.43)


@dataclass
class Net:
    name: str
    items: list | None   # declared items, or None (inferred from the drivers)
    drivers: list        # [Ref]
    consumers: list      # [Ref]
    line: int
    limited: bool = False  # the source says each maker on it is limited (silences CLOG only)
    when: Cond | None = None   # a gated net: its route's inserters move items while it holds
    width: int = 1         # 2.0.54: the lanes it takes, 1 or 2 (both lanes of one belt)
    lane: str | None = None    # 2.0.54: the lane (L or R) its items are on where it ends
    split: bool = False    # 2.0.76: one net per item, two to a belt (a lane each)
    why: str | None = None     # 2.1: `limited "..."`, what limits the net (shown, not checked)
    each: bool = False     # 2.1: `net each`: one net per Stack cell, cell k with cell k
    any: bool = False      # 3.0: `net NAME any:` each driver reaches some consumer, each
    #                        consumer some driver (a pass-through, a split output)
    mode: str | None = None    # 4.0.35: `reach` | `balance` (fkcore.balance), None: not asked
    level: str = "belt"        # 4.0.35: `belt` | `lane`, what the mode asks of
    hold: bool = False         # 5.0: `net NAME hold:` its route stands as its net file has it
    straight: bool = False     # 5.0: `net NAME straight:` its route has no turn
    #: 5.0: the settings written on the net's line (`accept far`), as fkcore.settingwords has
    #: them: ((name, mode, weight, accept), ...)
    rungs: tuple = ()
    # 3.0 chained nets: `net gear: gears -> wp -> red`, every stage's refs in order (the middle
    # ones are pieces, instances with inout ports), and the branch lines `sp.a -> wp2 -> cable`,
    # each a list of stages starting with [piece.port]. None for a plain net.
    stages: list | None = None
    branches: list = field(default_factory=list)
    #: PLAN-FOOTPRINT wave 2: `net NAME: A -> B within "EXPR"` / `avoid "EXPR"`, footprints (in
    #: surface tiles, fkcore.footprint) its route keeps inside or off: [(mode, expression)]
    regions: list = field(default_factory=list)


@dataclass
class Signal:
    name: str
    game: str | None     # the pinned game signal, or None: the build picks one
    line: int


@dataclass
class Wire:
    name: str
    colour: str          # "red" | "green"
    drivers: list        # [Ref]: instances that put signals on it (a net: its belt reads)
    consumers: list      # [Ref]: instances or gated nets that read it
    line: int


@dataclass
class Behave:
    """A control loop's states and what is normal in each, as written (CIRCUITS-1.1.md §4)."""
    name: str
    wire: str
    lines: list          # [(kind, text, line)], kind one of state, require, expect, cycle, fails
    line: int


@dataclass
class Expect:
    text: str
    line: int


@dataclass
class LadderLine:
    """``settings: SETTINGS`` or ``settings NAME, NAME: SETTINGS`` (5.0; ``ladder`` is the older
    word): ``names`` the nets and module instances of the body it sets (none: the body itself),
    ``settings`` as ``fkcore.settingwords`` has
    them."""
    names: list
    settings: tuple
    line: int


@dataclass
class Lanes:
    left: str            # the net on the left lane, looking downstream
    right: str           # the net on the right lane
    line: int


@dataclass
class Bundle:
    """``bundle NAME: a, b, c`` (2.1): the nets routed as one ribbon, belt k carrying nets[k]."""
    name: str
    nets: list           # [net name], in ribbon order
    line: int


@dataclass
class Assert:
    ref: Ref
    op: str
    rate: float          # items/s
    line: int


@dataclass
class Cover:
    kind: str            # "power" | "robots"
    name: str
    targets: list | None  # None = all
    params: dict
    line: int


@dataclass
class Copper:
    """``copper NAME: A -> B`` (2.1, power domains): a copper wire between two power domains, or a
    domain and one side of a power switch (``sw.left``, ``sw.right``). Each end is a ref: a
    domain's name, or an instance and its side."""
    name: str
    a: Ref
    b: Ref
    line: int


@dataclass
class Module:
    name: str
    line: int
    insts: list = field(default_factory=list)
    nets: list = field(default_factory=list)
    asserts: list = field(default_factory=list)
    covers: list = field(default_factory=list)
    coppers: list = field(default_factory=list)    # [Copper] (2.1, power domains)
    signals: list = field(default_factory=list)
    wires: list = field(default_factory=list)
    behaves: list = field(default_factory=list)
    expects: list = field(default_factory=list)
    lanes: list = field(default_factory=list)      # [Lanes]: two nets that share a belt
    bundles: list = field(default_factory=list)    # [Bundle]: nets routed as one ribbon (2.1)
    sets: list = field(default_factory=list)       # [Props]: properties on named objects (2.0.27)
    ports: list = field(default_factory=list)      # [Port]: the module's interface (2.0.28)
    wire_ports: list = field(default_factory=list)  # [WirePort]: circuit ports on its edge (5.1)
    size: tuple | None = None                      # (W, H) of its frame as written, or None
    #: 41-hull (PLAN-ORGANIC H2): `shape (x,y) (x,y) ...`, the frame as a closed polygon in tiles
    #: about the module's origin; ``size`` is then its bounding box from the origin
    shape: list | None = None
    #: 5.1 (ISOTROPY-AUDIT step 3): where the frame's top-left stands in the module's own
    #: coordinates, (x0, y0): ``box (x0,y0) (x1,y1)``, or a shape with corners behind the origin.
    #: ``size`` is then the box's (W, H) and ``shape`` is kept from the box's top-left; the
    #: elaborator places the inside so (``_shifted``), and every reader past it sees a frame
    #: from (0, 0) as before. (0, 0) for ``size WxH`` and a shape from the origin.
    shift: tuple = (0, 0)
    stacks: list = field(default_factory=list)     # [(near, far, line)]: stack pairs (2.0.48)
    dnps: list = field(default_factory=list)       # [Ref]: `dnp A, B.c` (2.0.63), do not populate
    buffer: bool = False                           # 2.1: `module NAME buffer { ... }`
    #: PLAN-FOOTPRINT wave 2: `keep-out "EXPR"` at a file's top level: [(expression, line)], a
    #: footprint (surface tiles) nothing the build lays may stand on
    keep_outs: list = field(default_factory=list)
    seeds: list = field(default_factory=list)        # [(net, [piece text], line)] (SPEC S4)
    unroutes: list = field(default_factory=list)     # [(net, line)]
    params: list = field(default_factory=list)     # [MParam]: `module NAME<p, q=v>` (2.1)
    ladders: list = field(default_factory=list)    # [LadderLine]: the body's `ladder` lines (5.0)
    args: dict | None = None                       # the values a substituted copy was made with


@dataclass
class MParam:
    """A module parameter (2.1): ``p`` (required, ``default`` None) or ``p=value``."""
    name: str
    default: object
    line: int


@dataclass
class Port:
    """A port declaration (2.0.28, PLAN-MODULES; lane-level in 2.0.29): a port is a **lane** of a
    belt end, so ``(side, pos, lane)``. ``items`` is the left lane's items, ``right`` the right
    lane's when the declaration is the pair ``A | B`` (``items`` is then the left lane, and the same
    item on both lanes is one item on both lanes: V1's ``Belt[item]``); ``lane`` is the pinned lane of a
    one-lane port (``@s4L``), or None: the build chooses it facing the partner."""
    name: str
    dir: str             # "in" | "out" | "inout"
    items: list          # the left lane's items (several: a mixed lane)
    side: str            # "n" | "e" | "s" | "w"
    pos: int | None
    line: int
    lane: str | None = None    # "L" | "R" of a one-lane port, or None
    right: list | None = None  # the right lane's items: the port is the pair ``A | B``
    rate: float | None = None  # SPEC A5, `rate=RATE`: what crosses the boundary, of each item
    cell: tuple | None = None  # the pinned port's cell as written, ``@(x, y, side)``
    intermittent: bool = False  # SPEC A6, `intermittent`: joined and owed no rate

    @property
    def all_items(self):
        return list(self.items) + list(self.right or ())


@dataclass
class WirePort:
    """``port NAME : wire red|green @SIDE[POS]`` (5.1 wire ports, exp10 finding 19): a circuit
    connection point on a sealed module's edge. Inside the module it is a wire named NAME (``when
    NAME.S < N``, ``wire NAME red: a -> b``); from the parent it is ``inst.NAME``, an end of any
    wire of the same colour, and the two are one network."""
    name: str
    colour: str          # "red" | "green"
    side: str            # "n" | "e" | "s" | "w"
    pos: int | None
    line: int
    cell: tuple | None = None  # the pinned port's cell as written, ``@(x, y, side)``


@dataclass
class Props:
    """``set SEL: attr=value, ...`` (2.0.27, Rory 2026-10-25): a property on the objects a selector
    names. ``SEL`` is an instance (its machines), ``NAME.out`` / ``NAME.in`` (its hands), narrowed
    by ``-> NAME`` (the hand whose sink is that instance), as in
    ``set insm.out -> ibox: logistic=inserter<1000``."""
    target: str
    side: str | None          # None: the instance's machines; "out" / "in": its hands
    into: str | None          # the sink instance a hand must feed (``-> NAME``), or None
    attrs: dict               # attr -> value as written (a string; codec parses it)
    line: int
    wire: str | None = None   # the chest whose contents an ``if=`` reads (a lowered ``fill=``)
    inline: bool = False      # 2.1: an instance's (or its kind's) own cb./bp. parameters


@dataclass
class Kind:
    """``kind NAME = TARGET<params>`` (2.1): TARGET with ``params`` set. ``path`` is the file it
    is declared in (its errors name it)."""
    name: str
    target: str
    params: dict
    line: int
    path: str = "<fk>"


@dataclass
class Tiers:
    """``tiers NAME: E1, E2, ...`` (2.1): the entities ``machine=auto`` picks from for kind NAME,
    in order (the first is the default pick)."""
    name: str
    entities: list
    line: int
    path: str = "<fk>"


@dataclass
class File:
    path: str
    body: Module
    modules: dict = field(default_factory=dict)    # Name -> Module
    imports: list = field(default_factory=list)    # [(names, file, line)]
    kinds: dict = field(default_factory=dict)      # Name -> Kind (2.1)
    tiers: dict = field(default_factory=dict)      # Name -> Tiers (2.1)


# -- parser ---------------------------------------------------------------------------------------
class _P:
    def __init__(self, toks, path):
        self.t, self.i, self.path = toks, 0, path
        self.mparams = None          # the parameters of the module being read, None outside one
        self.modname = None

    def peek(self, k=0):
        return self.t[min(self.i + k, len(self.t) - 1)]

    def err(self, msg, tok=None):
        tok = tok or self.peek()
        raise FkSyntaxError(self.path, tok.line, msg)

    def next(self):
        tok = self.peek()
        self.i += 1
        return tok

    def accept(self, text):
        if self.peek().text == text and self.peek().kind in ("op", "word"):
            return self.next()
        return None

    def expect(self, text):
        tok = self.next()
        if tok.text != text:
            self.err(f"expected {text!r}, got {tok.text or tok.kind!r}", tok)
        return tok

    def word(self, what="name"):
        tok = self.next()
        if tok.kind == "param":
            self.err(f"expected {what}, got the parameter {tok.text}: {_WHERE}", tok)
        if tok.kind != "word":
            self.err(f"expected {what}, got {tok.text or tok.kind!r}", tok)
        return tok

    def name(self, what="name"):
        tok = self.word(what)
        if not _NAME.match(tok.text):
            self.err(f"{what} {tok.text!r} may not contain dashes", tok)
        return tok

    def pword(self, what="a word"):
        """A word, or a module parameter where a word may stand (2.1): ``$p`` or ``$p[k]``, kept
        as that text for elaboration to substitute."""
        tok = self.peek()
        if tok.kind != "param":
            return self.word(what).text
        self.next()
        name = tok.text[1:]
        if self.mparams is None:
            self.err(f"{tok.text}: a parameter is written inside a module that declares it, like "
                     f"module NAME<{name}> size WxH {{ ... }}", tok)
        if name not in self.mparams:
            have = ", ".join(self.mparams) or "none"
            self.err(f"{tok.text}: module {self.modname} has no parameter {name} (its "
                     f"parameters: {have})", tok)
        if self.peek().text == "[" and self.peek().kind == "op":
            self.next()
            k = self.next()
            if k.kind != "num" or not k.text.isdigit():
                self.err(f"{tok.text}[{k.text}]: an index is a whole number from 0, like "
                         f"{tok.text}[0]", k)
            self.expect("]")
            return f"{tok.text}[{int(k.text)}]"
        return tok.text

    def number(self):
        tok = self.next()
        if tok.kind == "param":
            self.err(f"expected a number, got the parameter {tok.text}: {_WHERE}", tok)
        if tok.kind != "num":
            self.err(f"expected a number, got {tok.text or tok.kind!r}", tok)
        v = float(tok.text)
        return int(v) if v.is_integer() and "." not in tok.text else v

    def rate(self):
        n = self.number()
        if self.accept("/"):
            unit = self.word("a rate unit (s, min, h)").text
            if unit not in _UNITS:
                self.err(f"unknown rate unit {unit!r}")
            return float(n) / _UNITS[unit]
        return n

    # stmt-level
    def file(self):
        body = Module("<factory>", 1)
        f = File(self.path, body)
        while self.peek().kind != "eof":
            tok = self.peek()
            if tok.text == "import" and tok.kind == "word":
                f.imports.append(self.import_())
            elif tok.text == "module" and tok.kind == "word":
                mod = self.module()
                if mod.name in f.modules:
                    self.err(f"module {mod.name} defined twice", tok)
                if mod.name in f.kinds:
                    self.err(f"{mod.name} is both a kind and a module: name one otherwise", tok)
                f.modules[mod.name] = mod
            elif self.at_kind():
                k = self.kind_decl()
                if k.name in f.kinds:
                    self.err(f"kind {k.name} defined twice", tok)
                if k.name in f.modules:
                    self.err(f"{k.name} is both a kind and a module: name one otherwise", tok)
                f.kinds[k.name] = k
            elif self.at_tiers():
                t = self.tiers_decl()
                if t.name in f.tiers:
                    self.err(f"tiers {t.name} written twice", tok)
                f.tiers[t.name] = t
            elif tok.text == "size" and tok.kind == "word" and self.peek(1).kind == "dim":
                # 2.0.43 (PLAN-GLOBAL phase B): a factory file's own frame, so a file body can be
                # imported as a module as it is; the root's placement may give one instead
                self.next()
                dim = self.next()
                w, h = (int(v) for v in dim.text.split("x"))
                if body.size is not None:
                    self.err("the file's size is written twice", dim)
                body.size = (w, h)
            else:
                self.stmt(body)
        if body.ports or body.wire_ports:
            p = (body.ports or body.wire_ports)[0]
            raise FkSyntaxError(self.path, p.line,
                                f"port {p.name}: a port is a module's interface; declare it inside "
                                "`module NAME { ... }`")
        return f

    def at_kind(self):
        """``kind NAME = ...`` (an instance named ``kind`` is ``kind = ...``)."""
        return (self.peek().text == "kind" and self.peek().kind == "word"
                and self.peek(1).kind == "word" and self.peek(2).text == "=")

    def kind_decl(self):
        """``kind NAME = TARGET<params>`` (2.1, PLAN-2.1 "B. kind")."""
        line = self.expect("kind").line
        name = self.name("kind name").text
        self.expect("=")
        target = self.name("a kind or module").text
        params = {}
        if self.accept("<"):
            if not self.accept(">"):
                while True:
                    k, v = self.param()
                    if k in params:
                        self.err(f"parameter {k} given twice")
                    params[k] = v
                    if self.accept(">"):
                        break
                    self.expect(",")
        if self.peek().kind != "eof" and self.peek().line == line:
            self.err(f"kind {name}: a kind line is `kind NAME = KIND<params>` and nothing more")
        return Kind(name, target, params, line, self.path)

    def at_tiers(self):
        """``tiers NAME: ...`` (an instance named ``tiers`` is ``tiers = ...``)."""
        return (self.peek().text == "tiers" and self.peek().kind == "word"
                and self.peek(1).kind == "word" and self.peek(2).text == ":")

    def tiers_decl(self):
        """``tiers NAME: E1, E2, ...`` (2.1, PLAN-2.1 "C. tiers")."""
        line = self.expect("tiers").line
        name = self.name("kind name").text
        self.expect(":")
        ents = [self.word("an entity").text]
        while self.accept(","):
            ents.append(self.word("an entity").text)
        if len(set(ents)) != len(ents):
            self.err(f"tiers {name}: an entity is listed twice")
        if self.peek().kind != "eof" and self.peek().line == line:
            self.err(f"tiers {name}: a tiers line is `tiers KIND: ENTITY, ENTITY, ...`")
        return Tiers(name, ents, line, self.path)

    def import_(self):
        line = self.expect("import").line
        names = [self.name("module name").text]
        while self.accept(","):
            names.append(self.name("module name").text)
        self.expect("from")
        tok = self.next()
        if tok.kind != "string":
            self.err("expected a file name in quotes", tok)
        return names, tok.text[1:-1], line

    def module(self):
        line = self.expect("module").line
        mod = Module(self.name("module name").text, line)
        if self.accept("<"):
            mod.params = self.module_params(mod.name)
        if self.accept("buffer"):
            mod.buffer = True
        if self.accept("size"):
            tok = self.peek()
            if tok.kind == "param":
                self.err(f"size {tok.text}: {_WHERE}; a module's frame is written `size WxH`", tok)
            if tok.kind != "dim":
                self.err("a module's frame is written `size WxH`, like size 24x10", tok)
            self.next()
            w, h = (int(v) for v in tok.text.split("x"))
            if w < 1 or h < 1:
                self.err(f"size {tok.text}: a frame is at least 1x1", tok)
            mod.size = (w, h)
        elif self.accept("box"):
            mod.size, mod.shift = self.frame_box(mod.name)
        elif self.accept("shape"):
            mod.shape, mod.size, mod.shift = self.shape(mod.name)
        if self.accept("buffer"):
            if mod.buffer:
                self.err(f"module {mod.name}: buffer is written twice")
            mod.buffer = True
        self.expect("{")
        self.mparams, self.modname = [p.name for p in mod.params], mod.name
        try:
            while not self.accept("}"):
                if self.peek().kind == "eof":
                    self.err(f"module {mod.name} is not closed")
                self.stmt(mod)
        finally:
            self.mparams = self.modname = None
        return mod

    def _corner(self, modname, what):
        """One ``(x, y)`` of whole tiles: -> (x, y, its closing token)."""
        self.expect("(")
        x = self.number()
        self.expect(",")
        y = self.number()
        tok = self.expect(")")
        if not isinstance(x, int) or not isinstance(y, int):
            self.err(f"module {modname}: {what} ({x}, {y}) is not a cell: whole numbers only",
                     tok)
        return x, y, tok

    def frame_box(self, modname):
        """``box (x0,y0) (x1,y1)`` where ``size WxH`` stands on a module line: the frame as a
        closed pair of cells in any quadrant about the module's origin cell, its top-left cell
        (x0, y0) and its bottom-right cell (x1, y1), both in the box. ``size WxH`` is
        ``box (0,0) (W-1,H-1)``. -> ((W, H), (x0, y0))."""
        x0, y0, _tok = self._corner(modname, "box cell")
        x1, y1, tok = self._corner(modname, "box cell")
        if x1 < x0 or y1 < y0:
            self.err(f"module {modname}: box ({x0},{y0}) ({x1},{y1}): the second cell is the "
                     "bottom-right one, east and south of the first, like box (-10,-4) (5,7)", tok)
        if self.peek().kind == "word" and self.peek().text in ("size", "shape", "box"):
            self.err(f"module {modname}: a frame is a size, a box or a shape, not two")
        return (x1 - x0 + 1, y1 - y0 + 1), (x0, y0)

    def shape(self, modname):
        """``shape (x,y) (x,y) (x,y) ...`` where ``size WxH`` stands on a module line (41-hull,
        PLAN-ORGANIC H2): the frame as a closed polygon whose vertices are cells about the
        module's origin cell, in any quadrant; a cell is in when its centre is on or inside it. -> (vertices from the shift, the bounding box (W, H) from
        the shift, the shift): the shift is (0, 0) for a polygon from the origin, else its
        bounding box's top-left (``Module.shift``). Three vertices at least and whole numbers are
        the grammar; whether the polygon is simple is the elaborator's ``bad-shape`` check, not a
        syntax error."""
        verts = []
        while self.peek().text == "(" and self.peek().kind == "op":
            self.next()
            x = self.number()
            self.expect(",")
            y = self.number()
            tok = self.expect(")")
            if not isinstance(x, int) or not isinstance(y, int):
                self.err(f"module {modname}: shape vertex ({x}, {y}) is not a cell: whole "
                         "numbers only", tok)
            verts.append((x, y))
        if len(verts) < 3:
            self.err(f"module {modname}: a shape is three or more corners, like "
                     "shape (0,0) (19,0) (19,9) (10,15) (0,9)")
        if self.peek().kind == "word" and self.peek().text in ("size", "box"):
            self.err(f"module {modname}: a frame is a size, a box or a shape, not two")
        sx = min(0, min(v[0] for v in verts))
        sy = min(0, min(v[1] for v in verts))
        verts = [(x - sx, y - sy) for x, y in verts]
        w = max(v[0] for v in verts) + 1
        h = max(v[1] for v in verts) + 1
        return verts, (w, h), (sx, sy)

    def module_params(self, modname):
        """``<p, q=default, ...>`` after a module's name (2.1): a parameter without a default is
        required. A default is a value as an instance gives one, and names no parameter."""
        out = []
        if self.accept(">"):
            return out
        while True:
            tok = self.peek()
            name = self.name("parameter").text
            if name in RESERVED:
                self.err(f"module {modname}<{name}>: {name} is a parameter every Stack or "
                         f"instance takes itself ({', '.join(RESERVED)}), so a module can't "
                         "declare it: name it otherwise", tok)
            if any(p.name == name for p in out):
                self.err(f"module {modname}: parameter {name} is declared twice", tok)
            default = self.value() if self.accept("=") else None
            out.append(MParam(name, default, tok.line))
            if self.accept(">"):
                return out
            self.expect(",")

    def port(self, mod=None):
        """``port NAME : in|out|inout ITEM[, ITEM][ | ITEM[, ITEM]] @SIDE[L|R]`` or
        ``@(x, y, SIDE[L|R])`` (2.0.29,
        PLAN-MODULES): a port is **one lane** of a belt end, or the pair ``A | B`` = the two lanes
        of one belt end (left = A, right = B, as ``lanes A | B``)."""
        line = self.expect("port").line
        name = self.name("port name").text
        self.expect(":")
        direction = self.word("in, out, inout or wire").text
        if direction == "wire":
            return self.wire_port(name, line, mod)
        if direction not in ("in", "out", "inout"):
            self.err(f"a port carries items in, out or inout, or is a circuit wire (port {name} : "
                     f"wire red @n4), got {direction!r}")
        left = [self.pword("item")]
        while self.accept(","):
            left.append(self.pword("item"))
        right = None
        if self.accept("|"):                 # the pair: what comes before it is the left lane
            right = [self.pword("item")]
            while self.accept(","):
                right.append(self.pword("item"))
        tok, side, pos, lane, cell = self.port_edge(mod, name)
        if right is not None and lane is not None:
            self.err(f"port {name}: a pair is both lanes, so drop the {lane}", tok)
        rate, intermittent = None, False
        while self.peek().line == tok.line and self.peek().kind == "word":
            if self.peek().text == "rate" and self.peek(1).text == "=":
                # SPEC A5: what crosses the boundary here, of each item the port carries
                at = self.next()
                self.next()
                rate = float(self.rate())
                if rate <= 0:
                    self.err(f"port {name} rate={rate:g}: a port's rate is above zero; a port "
                             "that is joined and owed no rate is `intermittent`", at)
            elif self.peek().text == "intermittent":
                # SPEC A6: the port is owed joining only
                self.next()
                intermittent = True
            else:
                break
        if rate is not None and intermittent:
            self.err(f"port {name}: rate= says what crosses the port and intermittent that "
                     "nothing is owed across it: write one of them", tok)
        return Port(name, direction, left, side, pos, line, lane, right, rate, cell,
                    intermittent)

    def port_edge(self, mod, name, lanes=True):
        """A port's place after its items: ``@SIDE[L|R]`` (the build chooses the cell) or the
        edge ``@(x, y, SIDE[L|R])``: the cell (x, y) of the module's own frame and the side of it
        the port opens on (SPEC.md part 2). -> (the last token, side, the
        cell's place along that side from the frame's west or north end or None, lane or None,
        the cell or None)."""
        self.expect("@")
        cell = None
        if self.accept("("):
            x = self.number()
            self.expect(",")
            y = self.number()
            self.expect(",")
            word = self.word("a side: n, e, s or w")
            tok = self.expect(")")
            if not isinstance(x, int) or not isinstance(y, int):
                self.err(f"port {name}: ({x}, {y}) is not a cell: whole numbers only", tok)
            cell = (x, y)
        else:
            tok = word = self.word("a side: n, e, s or w, or an edge like (0, 4, w)")
        text = word.text
        lane = text[1:].upper() if lanes and text[1:] in ("L", "R", "l", "r") else None
        if text[0] not in "nesw" or (text[1:] and lane is None):
            if text[1:].rstrip("LRlr").isdigit():
                self.err(f"port {name} @{text}: a pinned port names its cell and the side of it "
                         f"the port opens on, like @(0, 4, {text[0]}{text[1:].lstrip('0123456789')})",
                         word)
            self.err(f"port {name} @{text}: a port's side is n, e, s or w"
                     + (", with its lane like wL" if lanes else " (a wire has no lanes)")
                     + "; pinned, it is an edge like @(0, 4, w)", word)
        side, pos = text[0], None
        if cell is not None:
            pos = self.edge_pos(mod, name, cell, side, tok)
        return tok, side, pos, lane, cell

    def edge_pos(self, mod, name, cell, side, tok):
        """The place of ``cell`` along ``side`` of ``mod``'s frame, from its west or north end;
        a cell that is not on that side of a declared frame is a syntax error."""
        x, y = cell
        sx, sy = mod.shift if mod is not None else (0, 0)
        pos = (x - sx) if side in "ns" else (y - sy)
        size = mod.size if mod is not None else None
        if size is None:
            return pos
        w, h = size
        want = None
        if mod.shape:
            from .frame import Frame
            try:
                at = Frame.from_polygon(mod.shape).boundary_at(side, pos)
            except ValueError:               # a bad shape is the elaborator's line
                return pos
            if at is not None:
                want = (at[0] + sx, at[1] + sy)
        elif 0 <= pos < (w if side in "ns" else h):
            want = {"n": (x, sy), "s": (x, sy + h - 1), "w": (sx, y), "e": (sx + w - 1, y)}[side]
        if want is None:
            self.err(f"port {name} @({x}, {y}, {side}): module {mod.name}'s frame has no cell on "
                     f"its {side} side in that {'column' if side in 'ns' else 'row'}", tok)
        if want != (x, y):
            self.err(f"port {name} @({x}, {y}, {side}): that cell is not on the {side} side of "
                     f"module {mod.name}'s frame; the one in its "
                     f"{'column' if side in 'ns' else 'row'} is ({want[0]}, {want[1]})", tok)
        return pos

    def wire_port(self, name, line, mod=None):
        """The rest of ``port NAME : wire red|green @SIDE`` or ``@(x, y, SIDE)`` (5.1)."""
        colour = self.word("red or green").text
        if colour not in _COLOURS:
            self.err(f"port {name}: a wire port is red or green, got {colour!r}")
        _tok, side, pos, _lane, cell = self.port_edge(mod, name, lanes=False)
        return WirePort(name, colour, side, pos, line, cell)

    def stack_pairs(self):
        """``stack NEAR -> FAR[, NEAR -> FAR ...]`` (2.0.48, Rory 2026-10-26): the module is a cell
        that stacks in a line. NEAR is a port on the edge toward the stack's head, FAR the port on
        the opposite edge that meets the next cell's NEAR; the items flow whichever way the ports'
        own directions say (a feed head to tail, a product tail to head)."""
        line = self.expect("stack").line
        out = []
        while True:
            near = self.name("port name").text
            self.expect("->")
            far = self.name("port name").text
            out.append((near, far, line))
            if not self.accept(","):
                break
        return out

    def stmt(self, mod):
        tok = self.peek()
        if tok.kind == "param":
            self.word("a statement (an instance's name)")     # refused: $p names nothing
        if tok.kind == "word" and self.peek(1).kind == "param" and tok.text in (
                "net", "lanes", "bundle", "signal", "wire", "behave", "set", "port", "stack",
                "dnp"):
            self.next()
            self.word(f"the name after {tok.text}")             # refused: $p names nothing
        if tok.kind != "word":
            self.err(f"expected a statement, got {tok.text or tok.kind!r}")
        if tok.text == "net" and self.peek(1).kind == "word":
            mod.nets.append(self.net())
        elif tok.text == "lanes" and self.peek(1).kind == "word":
            mod.lanes.append(self.lanes())
        elif tok.text == "bundle" and self.peek(1).kind == "word" and self.peek(2).text == ":":
            mod.bundles.append(self.bundle())
        elif tok.text in ("settings", "ladder") and (self.peek(1).text == ":"
                                                    or self.peek(1).kind == "word"):
            mod.ladders.append(self.ladder_line())
        elif tok.text == "assert":
            mod.asserts.append(self.assert_())
        elif tok.text in _COVER_KINDS and self.peek(1).kind == "word" and self.peek(2).text == ":":
            mod.covers.append(self.cover())
        elif tok.text == "copper" and self.peek(1).kind == "word" and self.peek(2).text == ":":
            mod.coppers.append(self.copper())
        elif tok.text == "signal" and self.peek(1).kind == "word":
            mod.signals.append(self.signal())
        elif tok.text == "wire" and self.peek(1).kind == "word" and self.peek(2).text in _COLOURS:
            mod.wires.append(self.wire())
        elif tok.text == "behave" and self.peek(1).kind == "word" and self.peek(2).text == "on":
            mod.behaves.append(self.behave())
        elif tok.text == "set" and self.peek(1).kind == "word":
            mod.sets.append(self.props())
        elif tok.text == "port" and self.peek(1).kind == "word":
            p = self.port(mod)
            (mod.wire_ports if isinstance(p, WirePort) else mod.ports).append(p)
        elif tok.text == "stack" and self.peek(1).kind == "word" and self.peek(2).text == "->":
            mod.stacks += self.stack_pairs()
        elif tok.text == "dnp" and self.peek(1).kind == "word":
            # 2.0.63 (Rory, 2026-10-29): `dnp NAME[, A.B ...]`, do not populate: laid out and routed
            # as ever, but not built, and nothing of it in the model
            self.next()
            mod.dnps += self.refs()
        elif tok.text == "expect" and self.peek(1).text != "=":
            mod.expects.append(self.expect_line())
        elif tok.text in ("seed", "unroute") and self.peek(1).kind in ("word", "string") \
                and self.peek(2).text != "=":
            # SPEC S4: the designer's two words. `seed NET "PIECE", "PIECE"`: these pieces stand
            # and the toolkit completes the route around them; `unroute NET`: discard the route
            self.next()
            n = self.next()
            net = n.text[1:-1].strip() if n.kind == "string" else n.text
            if n.kind == "word" and self.peek().text in ("/", "."):
                # P5-NOTES 12: `seed fe_line/plates "..."`: a path is one name only in quotes
                path = net
                while self.peek().text in ("/", ".") and self.peek(1).kind == "word":
                    self.next()
                    path += "/" + self.next().text
                pieces = ""
                if tok.text == "seed":
                    pieces = " " + (self.peek().text if self.peek().kind == "string"
                                    else '"splitter 11,30 S"') + (
                        ", ..." if self.peek(1).text == "," else "")
                self.err(f'{tok.text} {path}: a net path needs quotes, so it reads as one '
                         f'name: {tok.text} "{path}"{pieces}', n)
            if mod.name != "<factory>":
                self.err(f"{tok.text} in module {mod.name}: a route's pieces are in the "
                         "factory's tiles; write it at the file's top level, the net by its "
                         'full name ("mall/fe")', n)
            if tok.text == "unroute":
                mod.unroutes.append((net, n.line))
            else:
                got = []
                while self.peek().kind == "string":
                    got.append(self.next().text[1:-1].strip())
                    if not self.accept(","):
                        break
                if not got:
                    self.err(f'seed {net}: name its pieces as a net file writes them, like '
                             f'seed {net} "splitter 11,30 S"', n)
                mod.seeds.append((net, got, n.line))
        elif tok.text == "keep-out" and self.peek(1).kind == "string":
            # PLAN-FOOTPRINT wave 2: a footprint nothing the build lays stands on
            self.next()
            s = self.next()
            if mod.name != "<factory>":
                self.err(f"keep-out in module {mod.name}: a footprint is in surface tiles; write "
                         "it at the file's top level (or in the surface file), or keep the "
                         "module's inside off it with its shape", s)
            if not s.text[1:-1].strip():
                self.err('keep-out "": name a footprint (fk fp), like keep-out "water ^2"', s)
            mod.keep_outs.append((s.text[1:-1].strip(), s.line))
        elif self.at_kind():
            self.err("a kind is declared at a file's top level, not inside a module")
        elif self.at_tiers():
            self.err("tiers are declared at a file's top level, not inside a module")
        elif self.peek(1).text == "=":
            mod.insts.append(self.inst())
        else:
            self.err(f"expected an instance, net, assert or cover, got {tok.text!r}")

    def rest_of_line(self, line):
        """The tokens left on source line ``line``, joined as written (one space between)."""
        out = []
        while self.peek().kind != "eof" and self.peek().line == line:
            out.append(self.next().text)
        text = " ".join(out)
        return re.sub(r" ?([.,:]) ?", lambda m: m.group(1) + (" " if m.group(1) != "." else ""),
                      text).strip()

    def props(self):
        """``set SEL: attr=value, ...`` (2.0.27, Rory 2026-10-25): SEL is NAME (its machines),
        NAME.out / NAME.in (its hands), narrowed by ``-> NAME`` (the hand whose sink is that)."""
        line = self.expect("set").line
        target = self.name("an instance name").text
        side = None
        # exp10 finding 16: `set LIT.NAME: ...`, a Literal's named machine (or a module's
        # instance, `shed.latch`); `.out` / `.in` after it still name hands
        while self.accept("."):
            tok = self.word("out, in or a name inside the instance")
            if tok.text in ("out", "in"):
                side = tok.text
                break
            if not _NAME.match(tok.text):
                self.err(f"set {target}.{tok.text}: a name may not contain dashes; hands are "
                         f"{target}.out or {target}.in", tok)
            target += "." + tok.text
        into = None
        if self.accept("->"):
            into = self.name("the instance a hand feeds").text
        self.expect(":")
        attrs = {}
        while True:
            key = self.word("a property: logistic, if, filter, read, signal, signals, cb.FIELD or "
                            "bp.FIELD").text
            raw = key in RAW_PREFIXES and self.peek().text == "."
            if raw:
                key = self.raw_key(key)
            if key in attrs:
                self.err(f"property {key} given twice")
            self.expect("=")
            attrs[key] = Raw(self.raw_value()) if raw else self.prop_value(line)
            if not self.accept(","):
                break
        return Props(target, side, into, attrs, line)

    def raw_key(self, prefix):
        """After ``cb`` / ``bp``: ``.FIELD`` -> ``cb.FIELD``."""
        self.expect(".")
        tok = self.word(f"a blueprint field after {prefix}.")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", tok.text):
            self.err(f"{prefix}.{tok.text}: a blueprint field is a word of letters, digits and _",
                     tok)
        return f"{prefix}.{tok.text}"

    def raw_value(self):
        """A raw setting's value (2.1): a number, a quoted string, true, false, a bare word (a
        string), an object ``{key: value, ...}`` or a list ``[value, ...]``. Inside a module a
        value may be ``$p`` and a string may hold ``$p``: elaboration substitutes them."""
        tok = self.peek()
        if tok.kind == "param":
            return self.pword("a value")
        if tok.kind == "num":
            return self.number()
        if tok.kind == "string":
            self.next()
            return tok.text[1:-1]
        if tok.kind == "word":
            self.next()
            return {"true": True, "false": False}.get(tok.text, tok.text)
        if tok.text == "{":
            self.next()
            out = {}
            if self.accept("}"):
                return out
            while True:
                k = self.next()
                if k.kind not in ("word", "string"):
                    self.err(f"an object's key is a word or a quoted string, got "
                             f"{k.text or k.kind!r}", k)
                key = k.text[1:-1] if k.kind == "string" else k.text
                if key in out:
                    self.err(f"key {key} given twice", k)
                self.expect(":")
                out[key] = self.raw_value()
                if self.accept("}"):
                    return out
                self.expect(",")
        if tok.text == "[":
            self.next()
            out = []
            if self.accept("]"):
                return out
            while True:
                out.append(self.raw_value())
                if self.accept("]"):
                    return out
                self.expect(",")
        self.err("a raw value is a number, a quoted string, true, false, a word, {key: value, ...} "
                 f"or [value, ...], got {tok.text or tok.kind!r}", tok)

    def prop_value(self, line):
        """A property value as written, without the spaces around ``<``, ``>`` and ``=``
        (``inserter < 1000`` -> ``inserter<1000``)."""
        out = []
        while self.peek().kind != "eof" and self.peek().line == line and self.peek().text != ",":
            out.append(self.pword() if self.peek().kind == "param" else self.next().text)
        return re.sub(r" ?([<>=]) ?", r"\1", " ".join(out)).strip()

    def signal(self):
        line = self.expect("signal").line
        name = self.name("signal name").text
        game = None
        if self.accept("="):
            game = self.pword("a game signal (signal-T, iron-plate)")
        return Signal(name, game, line)

    def wire(self):
        line = self.expect("wire").line
        name = self.name("wire name").text
        colour = self.next().text
        self.expect(":")
        drivers = self.refs()
        consumers = self.refs() if self.accept("->") else []
        return Wire(name, colour, drivers, consumers, line)

    def operand(self):
        tok = self.name("a wire, network or instance")
        parts = [tok.text]
        if self.peek().text != ".":
            self.err(f"a condition reads W.no-signal, network.ITEM or INSTANCE.no-signal, got "
                     f"{tok.text!r}", tok)
        while self.accept("."):
            if self.peek().kind == "param" and self.peek(1).text == ".":
                self.word("a wire, network or instance")      # refused: a name
            parts.append(self.pword("a signal"))
        return Operand(parts[:-1], parts[-1])

    def cond(self):
        line = self.peek().line
        left = self.operand()
        op = self.next()
        text = "=" if op.text == "==" else op.text
        if text not in COMPARATORS:
            self.err(f"expected a comparison ({', '.join(COMPARATORS)}), got {op.text!r}", op)
        nxt = self.peek()
        if nxt.kind == "num":
            right = self.number()
        elif nxt.kind == "word" and nxt.text == "auto" and self.peek(1).text != ".":
            self.next()                 # the library (2.1): the amount the loop's recipes need
            right = "auto"
        elif nxt.kind == "param" and self.peek(1).text != ".":
            right = self.pword("a number")      # a module parameter's number (2.1): `< $amount`
        else:
            right = self.operand()
        return Cond(left, text, right, line)

    def behave(self):
        line = self.expect("behave").line
        name = self.name("behave name").text
        self.expect("on")
        wire = self.name("wire name").text
        self.expect("{")
        lines = []
        while not self.accept("}"):
            tok = self.next()
            if tok.kind == "eof":
                self.err(f"behave {name} is not closed", tok)
            if tok.text not in _BEHAVE:
                self.err(f"a behave line starts with {', '.join(_BEHAVE)}, got {tok.text!r}", tok)
            lines.append((tok.text, self.rest_of_line(tok.line), tok.line))
        return Behave(name, wire, lines, line)

    def expect_line(self):
        tok = self.expect("expect")
        return Expect(self.rest_of_line(tok.line), tok.line)

    def ref(self):
        tok = self.name("instance name")
        parts, star = [tok.text], False
        while True:
            if self.peek().text == "[" and self.peek().kind == "op":
                parts.append(self.cell_index(parts))
                continue
            if self.peek().text != ".":
                break
            self.next()
            if self.accept("*"):
                star = True
                break
            parts.append(self.name("instance name").text)
        return Ref(parts, star, tok.line)

    def cell_index(self, parts):
        """``[k]``, ``[-1]`` or ``[*]`` after a Stack's name (2.1, cells within cells): one cell,
        counted from 0 (from the end when negative), or every cell. Kept as the part ``"[k]"``."""
        self.expect("[")
        tok = self.next()
        if tok.text == "*":
            k = "*"
        elif tok.kind == "num" and re.fullmatch(r"-?\d+", tok.text):
            k = str(int(tok.text))
        else:
            self.err(f"{'.'.join(parts)}[{tok.text}]: a Stack's cell is [k] (a whole number, from "
                     "0; [-1] is the last) or [*] (every cell)", tok)
        self.expect("]")
        return f"[{k}]"

    def refs(self, ends=False):
        """Refs with commas between. ``ends``: a net's ends, each with what the designer wrote on
        it (SPEC A5, A6), on the ref's own line: ``rate=RATE`` or ``intermittent``."""
        out = [self.end_words(self.ref()) if ends else self.ref()]
        while self.peek().text == "," and self.peek(1).kind == "word" and self.peek(2).text != "=":
            self.next()
            out.append(self.end_words(self.ref()) if ends else self.ref())
        return out

    def end_words(self, ref):
        while self.peek().kind == "word" and self.peek().line == self.t[self.i - 1].line:
            tok = self.peek()
            if tok.text == "rate" and self.peek(1).text == "=":
                self.next()
                self.next()
                ref.rate = float(self.rate())
                if ref.rate <= 0:
                    self.err(f"{ref} rate={ref.rate:g}: a connection's rate is above zero; a "
                             "connection that is joined and owed no rate is `intermittent`", tok)
            elif tok.text == "intermittent":
                self.next()
                ref.intermittent = True
            else:
                break
        if ref.rate is not None and ref.intermittent:
            self.err(f"{ref}: rate= says what the connection is owed and intermittent that it is owed "
                     "none: write one of them")
        return ref

    def net(self):
        line = self.expect("net").line
        # 2.1: `net each NAME: A[*].P -> B[*].Q`, one net per cell (a net named `each` stays one)
        each = self.peek().text == "each" and self.peek(1).kind == "word"
        if each:
            self.next()
        name = self.name("net name").text
        items = None
        if self.accept("items"):
            items = [self.pword("item")]
            while self.accept(","):
                items.append(self.pword("item"))
        width = 1
        rungs = []
        said_width = self.accept("width") is not None
        if said_width and self.peek().kind == "word" and self.peek().text in ("auto", "off"):
            # 12-08: nothing widens a net on its own any more
            self.err(f"net {name} width {self.peek().text}: {_words.RETIRED['width']} (a number "
                     "of lanes; nothing widens a net on its own)")
        elif said_width:
            tok = self.peek()
            width = self.number()
            if width != int(width) or width < 1 or width > 2 and width % 2:
                self.err(f"width {tok.text}: a net takes 1 lane, 2 (both lanes of a belt) or "
                         "whole belts side by side, an even number of lanes (width 8 is four "
                         "belts)", tok)
            width = int(width)
            if each and width > 2:
                self.err(f"net each {name} width {width}: the nets of a net each are a ribbon "
                         "already, one belt each", tok)
        lane = None
        if self.accept("lane"):
            tok = self.word("lane")
            if tok.text not in ("L", "R"):
                self.err(f"lane {tok.text}: a lane is L or R (looking downstream)", tok)
            lane = tok.text
        mode, level = None, "belt"
        if self.peek().text in ("reach", "balance") and self.peek().kind == "word":
            # 4.0.35 (fkcore.balance): what reaching the consumers means
            mode = self.next().text
            if self.peek().text in ("belt", "lane") and self.peek().kind == "word":
                level = self.next().text
        any_ = self.accept("any") is not None
        if any_ and mode:
            self.err(f"net {name}: any relaxes reach (each driver some consumer) and {mode} "
                     f"asks more of it: write one of them")
        # 5.0 (PLAN-ROUTER D3, D4): the pin words, in either order; and `accept RUNG ...`, a
        # bottleneck on those settings is the designer's choice (fkcore.settingwords)
        straight = hold = False
        while self.peek().kind == "word" and self.peek().text in ("straight", "hold", "accept"):
            tok = self.next()
            if tok.text == "accept":
                if self.peek().kind == "word" and self.peek().text in _words.RETIRED:
                    self.err(f"net {name} accept {self.peek().text}: "
                             f"{_words.RETIRED[self.peek().text]}")
                if not (self.peek().kind == "word" and _words.is_setting(self.peek().text)):
                    self.err(f"net {name} accept: accept names a setting, like accept far (one "
                             f"of {', '.join(_words.HAND_SETTINGS + _words.SETTINGS)}, or an "
                             "inserter's name)")
                while self.peek().kind == "word" and _words.is_setting(self.peek().text):
                    rungs.append((self.next().text, None, None, True))
                continue
            if (straight if tok.text == "straight" else hold):
                self.err(f"net {name}: {tok.text} is written once", tok)
            straight, hold = straight or tok.text == "straight", hold or tok.text == "hold"
        split = self.accept("split") is not None
        if split and straight:
            self.err(f"net {name} straight split: split lays its items as lane pairs, which the "
                     "straight word does not reach; write one of them")
        if straight and width > 1:
            self.err(f"net {name} width {width} straight: straight is for a net on one lane of "
                     "one belt (a wide net is a ribbon or a pair)")
        limited = self.accept("limited") is not None
        why = None
        if limited and self.peek().kind == "string":
            # 2.1: `limited "..."`, what limits the net, in the source's own words
            tok = self.next()
            why = tok.text[1:-1].strip()
            if not why:
                self.err("limited \"\": say what limits the net, or write a bare limited", tok)
        if self.peek().kind == "word" and self.peek().text == "rate":
            # 5.0.26 (exp10): the bare "expected ':', got 'rate'" said nothing of where it goes
            self.err(f"net {name} rate=: a net has no rate of its own; write rate= on a connection "
                     f"(`net {name}: a -> b rate=2/s`), on a port, or as an assert "
                     "(`assert b.rate >= 2/s`)", self.peek())
        self.expect(":")
        stages = [self.refs(ends=True)]
        self.expect("->")
        stages.append(self.refs(ends=True))
        while self.accept("->"):
            stages.append(self.refs(ends=True))
        for stage in stages[1:-1]:
            for r in stage:
                if r.rate is not None or r.intermittent:
                    self.err(f"net {name}: {r} is a piece the net goes through, not a connection: "
                             "rate= and intermittent go on the net's drivers and consumers")
        when = self.cond() if self.accept("when") else None
        regions = []
        while self.peek().text in ("within", "avoid") and self.peek().kind == "word" \
                and self.peek(1).kind == "string":
            # PLAN-FOOTPRINT wave 2: the footprint its route keeps inside (within) or off (avoid)
            mode = self.next().text
            s = self.next()
            if not s.text[1:-1].strip():
                self.err(f'net {name} {mode} "": name a footprint (fk fp)', s)
            regions.append((mode, s.text[1:-1].strip()))
        net = Net(name, items, stages[0], stages[-1], line, limited, when, width, lane, split, why,
                  each=each, any=any_, mode=mode, level=level, hold=hold, straight=straight)
        net.regions = regions
        net.rungs = tuple(rungs)
        if len(stages) > 2:
            # 3.0 chained nets: the middle stages are pieces, one instance each
            if each:
                self.err(f"net each {name}: a chain goes through pieces one net at a time; "
                         "chain the cells' nets inside the cell")
            for stage in stages[1:-1]:
                if len(stage) != 1 or len(stage[0].parts) != 1 or stage[0].star:
                    self.err(f"net {name}: a chain's middle stage is one piece, an instance with "
                             f"inout ports (like wp in gears -> wp -> red), got "
                             f"{', '.join(str(r) for r in stage)}")
            net.stages = stages
        pieces = {s[0].parts[0] for s in stages[1:-1]}
        while (self.peek().kind == "word" and self.peek().line > line
               and self.peek().text in pieces and self.peek(1).text == "."
               and self.peek(2).kind == "word" and self.peek(3).text == "->"):
            # a branch line: one way out of a piece of this chain, on to its own consumers
            branch = [[self.ref()]]
            while self.accept("->"):
                stage = self.refs()
                branch.append(stage)
            for stage in branch[1:-1]:
                if len(stage) != 1 or len(stage[0].parts) != 1 or stage[0].star:
                    self.err(f"net {name}: a branch's middle stage is one piece, got "
                             f"{', '.join(str(r) for r in stage)}")
                pieces.add(stage[0].parts[0])
            if len(branch) < 2:
                self.err(f"net {name}: a branch line is PIECE.PORT -> ... (a way out of a piece, on "
                         "to its consumers)")
            net.branches.append(branch)
            if net.stages is None:
                net.stages = stages
        return net

    def ladder_line(self):
        """``settings [NAME (, NAME)*]: SETTINGS`` (or ``ladder ...``), the settings the rest of
        the source line."""
        word = self.next()
        line, kw = word.line, word.text
        names = []
        while not self.accept(":"):
            names.append(self.name("a net's or a module instance's name").text)
            if self.peek().text != ":":
                self.expect(",")
        if self.peek().line != line or self.peek().kind == "eof":
            self.err(f"{kw}: write the settings on the same line, like {kw}: far off, "
                     "accept count")
        words = self.rest_of_line(line)
        try:
            settings = _words.parse(words)
        except ValueError as e:
            raise FkSyntaxError(self.path, line, f"{kw}: {e}") from None
        if not settings:
            raise FkSyntaxError(self.path, line, f"{kw}: no setting is written")
        return LadderLine(names, settings, line)

    def lanes(self):
        line = self.expect("lanes").line
        left = self.name("net name").text
        if not self.accept("|"):
            self.err("two nets share a belt as lanes LEFT | RIGHT, like lanes ore | fuel")
        right = self.name("net name").text
        if right == left:
            self.err(f"lanes {left} | {right}: a net is one lane; name two nets")
        return Lanes(left, right, line)

    def bundle(self):
        line = self.expect("bundle").line
        name = self.name("bundle name").text
        self.expect(":")
        nets = [self.name("net name").text]
        while self.accept(","):
            nets.append(self.name("net name").text)
        if len(nets) < 2:
            self.err(f"bundle {name}: a ribbon is two nets or more, like bundle {name}: a, b")
        seen = set()
        for n in nets:
            if n in seen:
                self.err(f"bundle {name}: net {n} is named twice; each net is one belt of it")
            seen.add(n)
        return Bundle(name, nets, line)

    def assert_(self):
        line = self.expect("assert").line
        ref = self.ref()
        if ref.star or len(ref.parts) < 2 or ref.parts[-1] != "rate":
            self.err("assert needs <instance or net>.rate", self.t[self.i - 1])
        ref.parts = ref.parts[:-1]
        op = self.next()
        if op.text not in (">=", "<=", ">", "<", "=="):
            self.err(f"expected a comparison, got {op.text!r}", op)
        return Assert(ref, op.text, float(self.rate()), line)

    def cover(self):
        tok = self.next()
        name = self.name("coverage name").text
        self.expect(":")
        self.expect("cover")
        targets = None
        if not self.accept("all"):
            targets = self.refs()
        params = {}
        while self.accept(","):
            k, v = self.param()
            params[k] = v
        return Cover(tok.text, name, targets, params, tok.line)

    def copper(self):
        line = self.expect("copper").line
        name = self.name("copper name").text
        self.expect(":")
        a = self.ref()
        self.expect("->")
        b = self.ref()
        if a.star or b.star:
            self.err("copper joins one domain or one switch side to another, not X.*")
        return Copper(name, a, b, line)

    def inst(self):
        tok = self.name("instance name")
        self.expect("=")
        kind = self.name("template or module").text
        params, hints = {}, {}
        if self.accept("<"):
            if not self.accept(">"):
                while True:
                    k, v = self.param()
                    if k in params:
                        self.err(f"parameter {k} given twice")
                    params[k] = v
                    if self.accept(">"):
                        break
                    self.expect(",")
        conns = None
        if self.accept("("):                     # a Bus's connection list (2.0.32): name: ref, in order
            conns = []
            if not self.accept(")"):
                while True:
                    ckind = None
                    if (self.peek().text in ("dual", "left", "right")
                            and self.peek(2).text == ":"):   # left fg: rib.iron, not fg: left.thing
                        ckind = self.next().text
                    cname = self.name("a connection name").text
                    self.expect(":")
                    cref = self.ref()
                    if any(n == cname for n, _r, _k in conns):
                        self.err(f"connection {cname} given twice")
                    conns.append((cname, cref, ckind))
                    if self.accept(")"):
                        break
                    self.expect(",")
        while self.peek().text == "@":
            self.hint(hints)
        when = self.cond() if self.accept("when") else None
        size, gap, lifecycle = self.placement(tok.line, hints)
        return Inst(tok.text, kind, params, hints, tok.line, when, conns, size, gap, lifecycle)

    def hint(self, hints):
        """One ``@`` hint: ``@(x, y[, rot r])`` or ``@patch(resource)`` (a resource may be written
        as a string, so a patch number survives: ``@patch("iron-ore#2")``, 2.0.43)."""
        self.expect("@")
        if self.accept("patch"):
            self.expect("(")
            tok = self.next()
            if tok.kind not in ("word", "string"):
                self.err('expected a resource, or "resource#n" in quotes', tok)
            hints["patch"] = tok.text[1:-1] if tok.kind == "string" else tok.text
            self.expect(")")
            return
        self.expect("(")
        x = self.number()
        self.expect(",")
        y = self.number()
        rot = 0
        if self.accept(","):
            self.expect("rot")
            rot = self.number()
        tok = self.expect(")")
        if not all(isinstance(v, int) for v in (x, y, rot)):
            self.err(f"@({x}, {y}, rot {rot}): a placement is a cell, whole numbers only", tok)
        hints["cell"] = (x, y, rot)
        hints["at"] = cell_hint(x, y, rot)

    def placement(self, line, hints):
        """The placement extras on an instance's own source line (2.0.43, PLAN-GLOBAL phase B):
        ``size WxH`` (the frame of a sealed instance: a plot's), ``gap N`` (tiles kept free around
        it for the root's routes), ``retired`` | ``temporary [until ...]`` (the lifecycles a
        surface ``place`` line has) and any ``@`` hint, in any order. They are that line's own
        words, so a statement on the next line — even one starting with ``size`` — is still read
        as a statement."""
        size, gap, lifecycle = None, 0, None
        while self.peek().line == line:
            word = self.peek().text
            if word == "@":
                self.hint(hints)
            elif word == "size" and self.peek(1).kind == "param":
                self.err(f"size {self.peek(1).text}: {_WHERE}", self.peek(1))
            elif word == "size" and self.peek(1).kind == "dim":
                self.next()
                dim = self.next()
                w, h = (int(v) for v in dim.text.split("x"))
                if w < 1 or h < 1:
                    self.err(f"size {dim.text}: a frame is at least 1x1", dim)
                size = (w, h)
            elif word == "gap" and self.peek(1).kind == "num":
                self.next()
                gap = self.number()
                if not isinstance(gap, int) or gap < 0:
                    self.err(f"gap {gap}: whole tiles, 0 or more")
            elif word == "retired":
                self.next()
                lifecycle = "retired"
            elif word == "temporary":
                self.next()
                rest = self.rest_of_line(line)
                lifecycle = ("temporary " + rest) if rest else "temporary"
            else:
                break
        return size, gap, lifecycle

    def param(self):
        key = self.name("parameter").text
        if key in RAW_PREFIXES and self.peek().text == ".":
            # 2.1: a raw setting, cb.FIELD=VALUE or bp.FIELD=VALUE
            key = self.raw_key(key)
            self.expect("=")
            return key, Raw(self.raw_value())
        if not self.accept("="):
            return key, True
        return key, self.value()

    def value(self):
        """A parameter's value: a number (a rate), a string, ``auto``, a word or a list ``a|b``;
        inside a module, a word may be ``$p`` (2.1)."""
        tok = self.peek()
        if tok.kind == "num":
            return self.rate()
        if tok.kind == "string":
            self.next()
            return tok.text[1:-1]
        words = [self.pword("value")]
        if words[0] == "auto" and self.peek().text != "|":
            return self.auto()
        while self.accept("|"):
            words.append(self.pword("value"))
        return words[0] if len(words) == 1 else words

    def auto(self):
        """What follows ``auto``: nothing, or the bounds ``LO..HI``."""
        tok = self.peek()
        if tok.kind != "num":
            return Auto()
        lo = self.number()
        if not (self.accept(".") and self.accept(".")) or self.peek().kind != "num":
            self.err("a count's bounds are written auto LO..HI, like auto 1..30", tok)
        hi = self.number()
        if not (isinstance(lo, int) and isinstance(hi, int) and 1 <= lo <= hi):
            self.err(f"auto {lo}..{hi}: the bounds are whole numbers, 1 <= LO <= HI", tok)
        return Auto(lo, hi)


def parse(text, path="<fk>") -> File:
    return _P(tokenize(text, path), path).file()
