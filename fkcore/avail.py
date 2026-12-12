"""fkcore.avail: what the factory can build now, for a tier a design leaves to the toolkit.

A design or a build script may name a *family* instead of one prototype: ``inserter=any`` on an
instance, ``route --hand any``, ``cover power --pole any``, ``floorplan --bridge-power any``
(``auto`` and ``whatever`` say the same). :func:`choose` answers with one prototype of that family:

1. the first one in the family's own order that **robots can build now** (``supply.ghost_state``:
   the network holds as many as the design needs, so no ghost stalls): a hand's cheapest rung
   first, since ``fkcore.hands`` raises the connectors that need a faster one; a pole's best first,
   since no flow model sees a pole;
2. else the first one that is not needs-research (it can be made; SHORT says how far off it is);
3. else, when nothing was read, the build's own ``unread`` pick (``unread hand=fast-inserter
   pole=medium-electric-pole``), and with none an error that names the options: a build has no
   silent default. A library call outside any build, or ``fk check`` on one file, takes
   ``LIBRARY`` and its note says so. ``best`` walks the family the other way, for a hand: a
   fast inserter where the network can build one.

The tier is the *cheapest that works*, not the best there is: a plain inserter costs a third of a
fast one and carries 0.86/s, and `fkcore.hands` raises only the connectors whose flow needs more.
That is the 2026-10-25 run: 4 fast inserters pasted needs-research (research at 81%, none in the network)
while 50 plain inserters sat in the kit, and the burner row they fueled stood dead; the same run's
script had to say `--hand inserter` by hand to get plain ones everywhere.

The read is the snapshot ``out/avail.json``. A play build designs on the laptop, where there is no
game link (``agent/fk.py`` splits the script at ``diff``), so a host step writes it: ``report_bom
--stock live`` every build, and ``fk avail --save`` before the first one. Like ``out/force.json``
it is the last read, and every choice's note says what it saw.

Pure apart from one snapshot per process (:func:`use`), as ``route``'s ``--hand`` is.
"""
from __future__ import annotations

import contextlib
import json
import os
from dataclasses import dataclass

from . import supply

__all__ = ["hands", "POLES", "FAMILIES", "LIBRARY", "ANY", "BEST", "CANDIDATES", "Snapshot",
           "AvailError", "is_any", "is_best", "buildable", "choose", "drain", "install", "load",
           "save", "snapshot", "use", "using", "set_unread", "unread", "parse_unread", "missing",
           "state", "restore"]

#: short hands, LOWEST first (2.0.15, Rory 2026-10-25: "the default should probably be lowest"):
#: ``any`` is the cheapest the network can build, and ``fkcore.hands`` raises a connector that the
#: flow says cannot pass on a plain one. ``best`` asks for the other end of this list.
HANDS = ("inserter", "fast-inserter")
#: coverage poles, best first: the biggest supply area a 1x1 pole has, then the cheapest. A big pole
#: and a substation are 2x2 and are not coverage poles: ``--pole`` names them by hand. No flow model
#: sees a pole (its cost is the wire and the coverage), so ``any`` takes the better one.
POLES = ("medium-electric-pole", "small-electric-pole")
FAMILIES = {"hand": HANDS, "pole": POLES}
#: In a build (:func:`use`), ``any`` with nothing read has no default. A run always has a read
#: (``report_bom --stock live``, and the wrapper's ``fk avail --save`` before the first build); a
#: lab or a paper game has none, and its build script says what ``any`` takes there with an
#: ``unread`` line (:func:`set_unread`), or names the kind.
#: ``LIBRARY`` is only for what lays nothing for the game: a library call outside any build (a
#: unit test, a tool) and a command that only reads one design (``fk check``, ``fk rates``); its
#: note says no build chose it.
LIBRARY = {"hand": "fast-inserter", "pole": "medium-electric-pole"}
#: the option words of each family, as an error names them
_WORDS = {"hand": ("inserter=KIND on a row", "route --hand KIND"),
          "pole": ("cover power --pole KIND", "floorplan --bridge-power KIND")}
#: the words that ask for a family, and the one that takes the family's other end
ANY = frozenset({"any", "auto", "whatever", "best"})
BEST = frozenset({"best"})
#: what one snapshot reads: every prototype a family may choose
CANDIDATES = tuple(dict.fromkeys(HANDS + POLES))
_FILE = "avail.json"


class AvailError(ValueError):
    """``any`` with nothing to choose by: no stock read and no ``unread`` pick. A build step
    says it as a script error (``steps.StepError``)."""


def missing(family, want="any"):
    """The error for ``any`` of ``family`` with no stock read and no ``unread`` pick."""
    kinds = ", ".join(FAMILIES[family])
    first = FAMILIES[family][-1 if family == "hand" else 0]
    return AvailError(
        f"{family}={want}: no stock read (out/{_FILE}) to choose from: name the {family} kind "
        f"({kinds}, or another; e.g. {_WORDS[family][0].replace('KIND', first)} or "
        f"{_WORDS[family][1].replace('KIND', first)}), read the stock (fk avail --save on the "
        f"game host, or a build's report_bom --stock live), or say what any takes with no read "
        f"(unread {family}={first} in a .fkb, b.unread({family}=\"{first}\") in a build script)")


def is_any(word):
    """True for the words that ask for a family instead of a prototype (``any``, ``auto``)."""
    return isinstance(word, str) and word.strip().lower() in ANY


def is_best(word):
    """True for ``best``: the family's other end (a fast inserter; any pole's best is its default)."""
    return isinstance(word, str) and word.strip().lower() in BEST


@dataclass
class Snapshot:
    """The last read of what the game can build: a :class:`fkcore.supply.Supply`, and when."""
    sup: object = None                    # fkcore.supply.Supply, or None: never read
    tick: int = 0
    when: str = ""

    def known(self, name):
        return self.sup is not None and name in self.sup.entities

    def buildable(self, name, need=1):
        """True when robots can build ``name`` now by this read (:func:`buildable`)."""
        if self.sup is None or not self.known(name):
            return False
        return supply.ghost_state(self.sup, name, max(int(need or 1), 1))[0] is None

    def locked(self, name):
        """True when this read has ``name`` and its force has not researched it
        (:func:`locked`)."""
        if self.sup is None or not self.known(name):
            return False
        return supply.ghost_state(self.sup, name)[0] == "needs-research"


_snapshot = Snapshot()
_notes = []
#: the build's ``unread`` picks: {family: prototype} that ``any`` takes when nothing was read
_unread = {}
#: True once a build has read its game folder (:func:`use`): ``any`` with nothing read and no
#: ``unread`` pick is then an error, never ``LIBRARY``
_strict = False


def snapshot():
    """The snapshot this process uses (empty when nothing was read)."""
    return _snapshot


def install(sup, when="", tick=0):
    """Use ``sup`` as this process's snapshot (``report_bom --stock live`` and ``fk avail``)."""
    global _snapshot
    _snapshot = Snapshot(sup, int(tick or getattr(sup, "tick", 0) or 0), str(when))
    return _snapshot


def load(root):
    """The snapshot in ``<root>/out/avail.json``, else an empty one."""
    try:
        with open(os.path.join(root, "out", _FILE), encoding="utf-8") as fh:
            raw = json.load(fh)
        return Snapshot(supply.from_raw(raw), int(raw.get("tick") or 0), str(raw.get("when") or ""))
    except (OSError, ValueError, TypeError, KeyError):
        return Snapshot()


def use(root, strict=True):
    """Read ``<root>/out/avail.json`` into this process's snapshot; -> the snapshot. A build
    begins here, so the last build's ``unread`` picks go, and (``strict``) ``any`` with nothing
    read is an error from now on, never ``LIBRARY``. ``strict=False``: a command that only
    reads a design (``fk check``, ``fk rates``) and lays nothing for the game."""
    global _snapshot, _unread, _strict
    _snapshot = load(root)
    _unread = {}
    _strict = bool(strict)
    return _snapshot


def state():
    """What a build changes in this process (the snapshot, the unread picks, strictness), for
    :func:`restore` when it ends."""
    return _snapshot, dict(_unread), _strict


def restore(saved):
    """Put back what :func:`state` returned."""
    global _snapshot, _unread, _strict
    _snapshot, _unread, _strict = saved[0], dict(saved[1]), saved[2]


def parse_unread(words):
    """``unread``'s words (``hand=fast-inserter``, ``pole=medium-electric-pole``; a comma list
    too) -> {family: prototype}. Raises AvailError on a family or a word it does not know."""
    out = {}
    for word in words:
        for part in str(word).split(","):
            part = part.strip()
            if not part:
                continue
            fam, eq, name = part.partition("=")
            fam, name = fam.strip(), name.strip()
            if not eq or fam not in FAMILIES or not name or is_any(name):
                raise AvailError(f"unread {part}: FAMILY=KIND, the kind any takes when no stock "
                                 f"was read, for the families {', '.join(sorted(FAMILIES))} "
                                 "(e.g. unread hand=fast-inserter pole=medium-electric-pole)")
            out[fam] = name
    if not out:
        raise AvailError("unread FAMILY=KIND ...: e.g. unread hand=fast-inserter "
                         "pole=medium-electric-pole (what any takes when no stock was read)")
    return out


def set_unread(picks):
    """The build's ``unread`` line: {family: prototype} that ``any`` takes while no stock was
    read. Added to the picks set before; -> all of them."""
    for fam in picks:
        if fam not in FAMILIES:
            raise AvailError(f"unread: no family {fam!r} ({', '.join(sorted(FAMILIES))})")
    _unread.update(picks)
    return dict(_unread)


def unread():
    """The build's ``unread`` picks so far: {family: prototype}."""
    return dict(_unread)


def save(root, sup, when=""):
    """Write ``sup`` as ``<root>/out/avail.json`` (what a later, linkless build reads), and make it
    this process's snapshot. -> the path."""
    raw = {"tick": sup.tick, "force": sup.force, "surface": sup.surface, "networks": sup.networks,
           "when": when, "entities": list(sup.entities.values()),
           "recipes": list(sup.recipes.values()), "research": sup.research}
    out = os.path.join(root, "out")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, _FILE)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(raw, fh, indent=0, sort_keys=True)
        fh.write("\n")
    install(sup, when, sup.tick)
    return path


def choose(family, name=None, need=1):
    """(prototype, note) for ``name``: as given when it names one, else the family's choice now.

    ``any`` walks the family's list: a hand's lowest buildable rung first (``fkcore.hands`` raises
    the connectors that need more), a pole's best first. ``best`` walks it the other way (a fast
    inserter where the network can build one). ``need``: how many of them the design wants, so a
    tier the network holds only one or two of is not chosen for forty (that is a SHORT ghost rather
    than a needs-research one, and no better). The note is None for a name given, and one report line for a
    choice (it goes to the build log once).
    """
    if family not in FAMILIES:
        raise ValueError(f"avail: family is one of {', '.join(sorted(FAMILIES))}, got {family!r}")
    if not is_any(name):
        return name, None
    names = list(FAMILIES[family])
    want = "best" if is_best(name) else "any"
    if is_best(name):
        names.reverse()
    need = max(int(need or 1), 1)
    snap = _snapshot
    if snap.sup is None:
        if family in _unread:
            got = _unread[family]
            return got, _say(f"{family}={want}: {got} (no stock read: the build's unread line "
                             f"names it; out/{_FILE} comes from the game host, by report_bom "
                             f"--stock live or fk avail --save)")
        if _strict:
            raise missing(family, want)
        got = LIBRARY[family]
        return got, _say(f"{family}={want}: {got} (outside a build, which reads no stock: "
                         f"no build chose it)")
    unread, short, locked = [], [], []
    for got in names:
        if not snap.known(got):
            unread.append(got)
            continue
        state, why = supply.ghost_state(snap.sup, got, need)
        if state is None:
            return got, _say(f"{family}={want}: {got} ({why})")
        (locked if state == "needs-research" else short).append((got, why))
    if short:
        got, why = short[0]
        return got, _say(f"{family}={want}: {got} (SHORT, so it can be made: {why})")
    if locked:
        got, why = locked[0]
        return got, _say(f"{family}={want}: {got} (needs-research: {why})")
    if family in _unread:
        got = _unread[family]
        return got, _say(f"{family}={want}: {got} (the build's unread line; not read: "
                         f"{', '.join(unread)}; report_bom --stock live writes out/{_FILE})")
    if _strict:
        raise missing(family, want)
    got = LIBRARY[family]
    return got, _say(f"{family}={want}: {got} (outside a build; not read: {', '.join(unread)})")


def buildable(name, need=1):
    """True when robots can build ``name`` now (SHORT or needs-research is False; nothing read: False):
    what a standing route's inserter is judged by before it is given another hand."""
    return _snapshot.buildable(name, need)


def locked(name):
    """True when the snapshot read ``name`` and its force has not researched it (needs-research):
    a stored inside holding one (compiled on the lab, whose force has everything) is laid again.
    Not read, or only SHORT: False."""
    return _snapshot.locked(name)


@contextlib.contextmanager
def using(snap):
    """``snap`` (a :class:`Snapshot`) as this process's snapshot inside the ``with``, the one
    before it after; None leaves the snapshot as it is."""
    global _snapshot
    was = _snapshot
    if snap is not None:
        _snapshot = snap
    try:
        yield _snapshot
    finally:
        _snapshot = was


def _say(line):
    if line not in _notes:
        _notes.append(line)
    return line


def drain():
    """The notes of the choices made since the last drain, each once: the build log's lines."""
    global _notes
    out, _notes = _notes, []
    return out
