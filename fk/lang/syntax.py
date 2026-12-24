"""The syntax tree of ``.fk`` source (M1). Every node keeps its source line.

The grammar (the parser's docstring has it in full)::

    file     := (import | kind | module | param | stmt)*      # the top level is itself a design (M1)
    import   := 'import' Name (',' Name)* 'from' STRING        # M2
    kind     := 'kind' Name '=' Kind ('<' args '>')?           # M7
    param    := 'param' name ('=' value)?                      # a file's parameter (M8)
    module   := 'module' Name 'buffer'? ('<' mparams '>')? 'buffer'? area? 'buffer'? '{' stmt* '}'
                                                                                          # M13, M32
    area     := 'box' '(' e ',' e ')' '(' e ',' e ')' | 'shape' ('(' e ',' e ')')+   # G25, M13
    stmt     := inst | port | net | power | signal | wire | set | seed | unroute | data
    inst     := name '=' (Kind | '$' name) ('<' args '>')? '@' '(' e ',' e (',' 'rot' e)? ')' data?
                                                                         # M5; a kind by parameter, M37
    port     := 'port' name ':' ('in' | 'out') items? portat ('rate' '=' rate)? data?     # M16, M17, M20
    items    := lane ('|' lane)?     lane := item (',' item)*                             # N7
    item     := word | '$' name | set                                                     # M35
    set      := ('all' | 'fuel' Category?) ('@' quality ('..' quality)?)?                  # N12
              | 'port' name ':' 'wire' entity '.' connector                               # M18
              | 'port' name ':' 'power' entity '.' connector                              # M19
    portat   := '@' side lane? | '@' '(' e ',' e ',' side lane? ')'                       # G14 edge port
              | '@' 'cells' ('(' e ',' e ')')+ | '@' 'cells' 'box' '(' e ',' e ')' '(' e ',' e ')'   # M17
              | '@' entity '.' 'fluid' N                                                 # M39 a fluid box
    net      := 'net' name word* ':' conns '->' conns data?                               # M23, M24
    track    := 'track' name 'wait'? ':' ref (',' ref)* ('->' ref (',' ref)*)?           # RL6, RL11
    word     := reach | 'hold' | 'limited' STRING?                                        # N3, S5, N8
    conn     := ref ('rate' '=' rate)? 'intermittent'? ('duty' '=' e)?                    # A5, A6, M25, A2
    power    := 'power' name ':' ref '->' ref                                             # M26
    signal   := 'signal' name ('=' word)?                                                 # Y1
    wire     := 'wire' name ('red' | 'green') ':' ends '->' ends                          # Y3, Y4
    set      := 'set' entity ':' field '=' value (',' field '=' value)*                   # M28, Y8
    seed     := 'seed' net ':' entity-line                                                # S4
    unroute  := 'unroute' net                                                             # S4
    data     := 'data' '{' key '=' value (',' key '=' value)* '}'                         # M30
    list     := '[' (value ('*' e)? (',' value ('*' e)?)*)? ']'   # a word '*' N: N copies (M38)
    ref      := name index? ('/' name index?)* ('.' name)?        index := '[' (int | '*') ']'   # M3, M22
    rate     := e '/' ('s' | 'min' | 'h') | '(' e ')' '/' unit | '0'                      # M10
    e        := number | '$' name | e op e | '(' e ')' | fn '(' e (',' e)* ')'            # M9

The core kinds are ``Stack`` and ``Literal`` (M6); every other kind is a module or a ``kind``
line's name.
"""
from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Expr", "Rate", "Word", "Raw", "Repeat", "Ref", "Area", "Place", "Data", "Import", "KindDef", "Param", "Inst",
           "PortAt", "Port", "Conn", "Net", "PowerNet", "Signal", "WireEnd", "Wire", "Set",
           "Seed", "Unroute", "Track", "Module", "File", "REACH_MODES", "NET_WORDS", "CORE_KINDS"]

#: N3
REACH_MODES = ("reach belt", "reach lane", "balance belt", "balance lane", "any")
#: M24: the words a net may carry beside its reach mode
NET_WORDS = ("hold", "limited")
#: M6
CORE_KINDS = ("Stack", "Literal")


@dataclass(frozen=True)
class Expr:
    """A number expression over parameters (M9): kept as its text and its parsed tree, evaluated
    per instance by ``fk.lang.expr``. A plain number is an Expr with no parameters."""
    text: str
    tree: tuple            # ("num", v) | ("param", name) | (op, a, b) | ("call", fn, args)
    line: int = 0


@dataclass(frozen=True)
class Rate:
    """``rate=`` as written: an expression and its unit, written outside the expression (M10)."""
    expr: Expr
    per: str = "s"         # "s" | "min" | "h"


@dataclass(frozen=True)
class Word:
    """A bare word where a value is expected (an item, a name, ``iron-plate@rare``, ``belt``).
    A quoted string is a plain ``str``; ``true`` and ``false`` are ``bool``; a number or ``$name``
    is an :class:`Expr`."""
    text: str

    def __str__(self):
        return self.text


@dataclass(frozen=True)
class Raw:
    """A JSON-ish value as written, for ``set`` and ``data`` and an argument: ``{key: value}``
    (a dict), ``[value, ...]`` (a list). Inside it a literal number is an int or a float, a bare
    word is a :class:`Word`, a quoted string is a ``str``, and ``$name`` or a computed number is
    an :class:`Expr`, left for elaboration."""
    value: object

    def __hash__(self):
        return hash(repr(self.value))


@dataclass(frozen=True)
class Repeat:
    """``NAME * N`` inside a list (M38): N copies of the word NAME, N a whole number that may be
    an expression over parameters (M9, M10). Only a bare word repeats: ``$n * 2`` is a number."""
    word: Word
    count: Expr

    def __str__(self):
        return f"{self.word.text} * {self.count.text}"


@dataclass(frozen=True)
class Ref:
    """A path as written (M3): instance names, each with an optional Stack index (M22), then an
    optional port or connector name. ``index`` is an int, ``"*"`` or None for each part."""
    parts: tuple           # ((name, index), ...)
    port: str | None = None
    line: int = 0

    @property
    def path(self) -> str:
        """``a/b[3]/c`` (the instances, without the port)."""
        return "/".join(n + ("" if i is None else f"[{i}]") for n, i in self.parts)

    def __str__(self):
        return self.path + (f".{self.port}" if self.port else "")


@dataclass(frozen=True)
class Area:
    """``box (x0,y0) (x1,y1)`` or ``shape (x,y) ...`` about the origin (G25, M13). The cells may
    be expressions."""
    kind: str              # "box" | "shape"
    cells: tuple           # ((Expr, Expr), ...): two for a box, the vertices for a shape
    line: int = 0


@dataclass(frozen=True)
class Place:
    """``@(x, y, rot r)`` (G8, M5)."""
    x: Expr
    y: Expr
    rot: Expr | None = None


@dataclass(frozen=True)
class Data:
    """``data { key = value, ... }`` (M30): given no meaning."""
    items: tuple           # ((key, value), ...)


@dataclass(frozen=True)
class Import:
    names: tuple
    file: str
    line: int = 0


@dataclass(frozen=True)
class KindDef:
    """``kind Name = Kind<args>`` (M7)."""
    name: str
    kind: str
    args: tuple = ()       # ((name, value), ...); a value is an Expr, a word, a string or a Rate
    line: int = 0


@dataclass(frozen=True)
class Param:
    """A parameter of a module or a file, with or without a default (M8)."""
    name: str
    default: object = None
    has_default: bool = False
    line: int = 0


@dataclass(frozen=True)
class Inst:
    """``name = Kind<args> @(x, y, rot r)`` (M5). ``kind`` is ``$name`` where a parameter names
    the kind (M37)."""
    name: str
    kind: str
    args: tuple
    at: Place
    data: Data | None = None
    line: int = 0


def is_box(part) -> bool:
    """Is a part of a cell port's ``cells`` a box (two corner cells), and not one cell?"""
    return isinstance(part[0], tuple)


@dataclass(frozen=True)
class PortAt:
    """Where a port stands (G13, G14, M16, M17).

    An edge port: ``side`` and maybe ``lane``, pinned when ``cell`` is given, or pinned at a fluid
    box of an entity of the module's Literal when ``fluid`` is given (M39: ``@m.fluid2`` is
    ``("m", 2)``; the cell and side follow from the entity). A cell port: ``cells``, each a cell
    or a box of cells (two cells, its corners).
    """
    side: str | None = None
    lane: str | None = None        # "L" | "R"
    cell: tuple | None = None      # (Expr, Expr)
    cells: tuple | None = None     # ((Expr, Expr) | ((Expr, Expr), (Expr, Expr)), ...)
    fluid: tuple | None = None     # (entity, box number): M39


@dataclass(frozen=True)
class Port:
    """A port line (M16-M20). ``kind`` is ``edge``, ``cell``, ``wire`` or ``power``.

    ``items`` holds one tuple of items for each lane written (``a | b``: two). An edge port of
    two lanes is two ports (G14): written with two names (``port ore, fuel: in a | b``,
    ``names`` holds both and ``name`` the first) each is one lane, the first the left; written
    with one name it is a pair port, whose lanes are the ports ``NAME.l`` and ``NAME.r``."""
    name: str
    kind: str
    way: str | None = None         # "in" | "out" (G15)
    items: tuple = ()              # lanes of items: ((left...), (right...)) or ((items...),)
    at: PortAt | None = None
    rate: Rate | None = None       # the port's own ask (A5, M20)
    entity: str | None = None      # wire and power ports: an entity of the module's Literal
    connector: str | None = None
    data: Data | None = None
    line: int = 0
    names: tuple = ()              # G14: the two lanes' names, in lane order, or ()


@dataclass(frozen=True)
class Conn:
    """One connection of a net as written (M23, M24)."""
    ref: Ref
    rate: Rate | None = None
    intermittent: bool = False
    duty: Expr | None = None


@dataclass(frozen=True)
class Net:
    """``net name [words]: drivers -> consumers`` (M23)."""
    name: str
    drivers: tuple
    consumers: tuple
    reach: str | None = None       # one of REACH_MODES, None for the default (N3)
    hold: bool = False             # S5
    limited: bool = False          # M24
    data: Data | None = None
    line: int = 0
    limit: str | None = None       # N8: the text of `limited "TEXT"`; None when none is written


@dataclass(frozen=True)
class PowerNet:
    """``power labs: sw.right -> labfield.power`` (M26)."""
    name: str
    source: Ref
    target: Ref
    line: int = 0


@dataclass(frozen=True)
class Signal:
    """``signal x`` or ``signal x = signal-T`` (Y1)."""
    name: str
    pinned: str | None = None
    line: int = 0


@dataclass(frozen=True)
class WireEnd:
    """One end of a wire (Y4): a connector of a named entity of the module's Literal, or a wire
    port of an instance."""
    ref: Ref
    connector: str | None = None


@dataclass(frozen=True)
class Wire:
    """``wire NAME red|green: drivers -> readers`` (Y3)."""
    name: str
    colour: str
    drivers: tuple
    readers: tuple
    line: int = 0


@dataclass(frozen=True)
class Set:
    """``set ENTITY: field = value`` (M28, Y8). A value is kept as the game's blueprint has the
    field: a number, a string, a word, a JSON-ish object or list, with ``$param`` and signal
    names inside it left for elaboration."""
    entity: Ref
    fields: tuple          # ((field, value), ...)
    line: int = 0


@dataclass(frozen=True)
class Seed:
    """``seed NET: <entity line>`` (S4): a route piece the player owns."""
    net: str
    entity: str            # the entity line as written; fk.layout.text reads it
    line: int = 0


@dataclass(frozen=True)
class Unroute:
    """``unroute NET`` (S4): discard the route."""
    net: str
    line: int = 0


@dataclass(frozen=True)
class Mate:
    """``@s.o [by i] [to p.i [by o]]`` (M47, M48): the place of an instance by its faces.

    ``target`` is a face of another instance of the same module, or the module's own face; ``by``
    is the face of this instance that meets it, None where only one can. ``to`` and ``to_by`` say
    the same of the face at the other end, which sizes written ``fit`` are to reach."""
    target: Ref
    by: str | None = None
    to: Ref | None = None
    to_by: str | None = None
    line: int = 0


@dataclass(frozen=True)
class Lane:
    """One belt of an interface (M45): its name, the way the plug's items cross, its items. Or one
    track of it (RL4), two tiles wide, with no items: ``way`` is ``both`` where trains use it both
    ways."""
    name: str
    way: str
    items: tuple                   # as Port.items
    at: int | None = None          # tiles from the first lane; None: the tile after the last one
    rate: Rate | tuple | None = None    # a belt of two halves has a rate for each: (left, right)
    limited: bool = False          # N8: a mixed lane says what limits it, as its net would
    limit: str | None = None
    line: int = 0
    track: bool = False


@dataclass(frozen=True)
class Interface:
    """``interface NAME<params> { LANE: out ITEMS ... }`` (M45), or of tracks (RL4)."""
    name: str
    params: tuple = ()
    lanes: tuple = ()
    line: int = 0

    @property
    def tracks(self) -> bool:
        return self.lanes[0].track


@dataclass(frozen=True)
class Face:
    """``plug NAME: Interface<args> @(x, y, side)`` or ``socket ...`` (M46)."""
    name: str
    role: str                      # "plug" | "socket"
    kind: str
    args: tuple
    at: PortAt
    line: int = 0


@dataclass(frozen=True)
class Track:
    """``track NAME [wait]: PORT, PORT`` (RL6): the rail ports a train can drive between. With ``-> PORT, PORT``: from
    each of ``ports`` to each of ``to``, and no way back is asked for."""
    name: str
    ports: tuple                   # (Ref, ...)
    wait: bool = False             # RL11: a train may stop on the track that joins them
    to: tuple = ()                 # (Ref, ...)
    line: int = 0


@dataclass(frozen=True)
class Module:
    """A module definition, or a file's top level (M1, M13)."""
    name: str
    params: tuple = ()             # (Param, ...)
    area: Area | None = None
    body: tuple = ()               # the statements, in order
    data: Data | None = None
    line: int = 0
    buffer: bool = False           # M32: `module NAME buffer { ... }`


@dataclass(frozen=True)
class File:
    path: str
    imports: tuple = ()
    kinds: tuple = ()
    modules: tuple = ()            # (Module, ...)
    top: Module | None = None      # the file's own statements and parameters (M1)
    data: Data | None = None
    interfaces: tuple = ()         # (Interface, ...): M45
