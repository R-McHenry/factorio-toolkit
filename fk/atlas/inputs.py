"""What a player names on the command line, told apart by what each file holds (V16)."""
from __future__ import annotations

import gzip
import json
import os
from dataclasses import dataclass, field

from ..report import Misuse

__all__ = ["Inputs", "sort", "KINDS"]

KINDS = """a layout (.fkp) or a source (.fk) with its layout; a folder of layouts; a game folder
(its record.jsonl and plays); a play's record (.jsonl), its plan (.plan); a saved reading
(`fk read ... -o FILE`); a terrain file; rates a test game measured (`fk oracle ... -o FILE`)"""


@dataclass
class Inputs:
    """The files a bundle is made from, by what they are."""
    layouts: list = field(default_factory=list)         # .fkp files named one by one
    folders: list = field(default_factory=list)         # folders whose .fkp files come along
    sources: list = field(default_factory=list)         # .fk files
    record: str | None = None
    play: str | None = None
    plan: str | None = None
    readings: list = field(default_factory=list)
    grounds: list = field(default_factory=list)
    measured: list = field(default_factory=list)
    game: str | None = None                             # the game folder
    first: str = ""                                     # what the player named first

    def layout_files(self) -> list:
        """Every layout file now, those named one by one first."""
        out = list(self.layouts)
        for f in self.folders:
            try:
                out += [os.path.join(f, n) for n in sorted(os.listdir(f)) if n.endswith(".fkp")]
            except OSError:
                pass
        return _once(out)

    def files(self) -> list:
        """Every file whose change changes the bundle."""
        one = [self.record, self.play, self.plan]
        return [p for p in (*one, *self.layout_files(), *self.sources, *self.readings,
                            *self.grounds, *self.measured) if p]


def _once(paths) -> list:
    seen, out = set(), []
    for p in paths:
        k = os.path.normcase(os.path.abspath(p))
        if k not in seen:
            seen.add(k)
            out.append(os.path.abspath(p))
    return out


def _head(path: str) -> str:
    opened = gzip.open if path.endswith(".gz") else open
    with opened(path, "rt", encoding="utf-8", errors="replace") as f:
        return f.read(4096)


def _game(folder: str, out: Inputs):
    """A game folder: its record, the play that ran last there, that play's plan."""
    out.game = out.game or folder
    out.record = out.record or os.path.join(folder, "record.jsonl")
    plays = os.path.join(folder, "plays")
    if not os.path.isdir(plays):
        plays = folder
    try:
        with open(os.path.join(plays, "play.json"), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    said = os.path.join(plays, os.path.basename(str(st.get("record") or "").replace("\\", "/")))
    if os.path.isfile(said):
        play = said
    else:
        some = [os.path.join(plays, n) for n in os.listdir(plays)
                if n.endswith((".jsonl", ".jsonl.gz")) and ".robots." not in n
                and n not in ("record.jsonl", "writes.jsonl")]
        some = [p for p in some if '"row"' in _head(p)]
        play = max(some, key=os.path.getmtime, default=None)
    out.play = out.play or play
    if st.get("plan") and os.path.isfile(st["plan"]):
        out.plan = out.plan or st["plan"]


def sort(paths) -> Inputs:
    """The files and folders named, by kind. ``Misuse`` for one that is nothing fk writes."""
    out = Inputs()
    for given in paths:
        p = os.path.abspath(given)
        if not os.path.exists(p):
            from ..game.server import game_root
            named = os.path.join(game_root(), str(given))
            if os.path.isfile(os.path.join(named, "record.jsonl")):
                p = named                                   # a game folder by its name
            else:
                raise Misuse(f"atlas: there is no {given}", advice=f"it takes {KINDS}")
        out.first = out.first or p
        if os.path.isdir(p):
            _folder(p, given, out)
        elif p.endswith(".fk"):
            out.sources.append(p)
        elif p.endswith(".fkp"):
            out.layouts.append(p)
        elif p.endswith(".plan"):
            out.plan = p
        else:
            _by_content(p, given, out)
    for s in out.sources:
        _layout_of(s, out)
    if out.play and not out.plan:
        out.plan = _plan_near(out)
    return out


def _folder(p, given, out: Inputs):
    names = os.listdir(p)
    has = [n for n in names if n.endswith(".fkp")]
    if "record.jsonl" in names:
        _game(p, out)
        if has:
            out.folders.append(p)
        grounds = [os.path.join(p, n) for n in sorted(names) if n.startswith("ground") and n.endswith(".txt")]
        out.grounds += [g for g in grounds if _head(g).startswith("terrain 1 ")]
        plans = [n for n in names if n.endswith(".plan")]
        if len(plans) == 1:
            out.plan = out.plan or os.path.join(p, plans[0])
    elif has:
        out.folders.append(p)
    elif os.path.isdir(os.path.join(p, "out")) and any(n.endswith(".fkp")
                                                       for n in os.listdir(os.path.join(p, "out"))):
        out.folders.append(os.path.join(p, "out"))
    else:
        raise Misuse(f"atlas: {given} holds no layouts and no game's record",
                     advice=f"it takes {KINDS}")


def _by_content(p, given, out: Inputs):
    head = _head(p)
    first = head.lstrip()[:200]
    if p.endswith((".jsonl", ".jsonl.gz")):
        if '"cell"' in head.split("\n", 1)[0] and '"by"' in head:
            out.record = p
        elif '"row"' in head:
            out.play = p
        else:
            raise Misuse(f"atlas: {given} is neither a game's record nor a play's",
                         advice=f"it takes {KINDS}")
    elif first.startswith("terrain 1 "):
        out.grounds.append(p)
    elif first.startswith(("{", "[")):
        with open(p, encoding="utf-8") as f:
            doc = json.load(f)
        if isinstance(doc, dict) and "seen" in doc and "entities" in doc:
            out.readings.append(p)
        elif isinstance(doc, list) and doc and isinstance(doc[0], dict) and "got" in doc[0]:
            out.measured.append(p)
        elif isinstance(doc, dict) and "rows" in doc and "measured" in doc:
            out.measured.append(p)
        else:
            raise Misuse(f"atlas: {given} is JSON that is no reading and no measurement",
                         advice=f"it takes {KINDS}")
    elif "\n" in head and any(line.strip() and not line.startswith("#") and ":" in line
                              for line in head.splitlines()[:40]):
        out.plan = p                                        # a plan under another name
    else:
        raise Misuse(f"atlas: {given} is nothing it reads", advice=f"it takes {KINDS}")


def _layout_of(source: str, out: Inputs):
    """The compiled layout of a source named without one: ``out/NAME.fkp``, or beside it."""
    from .sources import named_by
    name = os.path.splitext(os.path.basename(source))[0]
    if any(named_by(p) == name for p in out.layout_files()):
        return
    folder = os.path.dirname(source)
    for got in (os.path.join(folder, "out", name + ".fkp"), os.path.join(folder, name + ".fkp")):
        if os.path.isfile(got):
            out.layouts.append(got)
            return
    raise Misuse(f"atlas: {source} has no layout beside it or in out/",
                 advice=f"fk compile {os.path.basename(source)}   (or name its .fkp file)")


def _plan_near(out: Inputs) -> str | None:
    """The plan of a play: named as the play is, beside it or beside the layouts' folder."""
    name = os.path.basename(out.play).split(".")[0] + ".plan"
    for folder in (os.path.dirname(out.play), *(os.path.dirname(f) for f in out.folders), *out.folders,
                   *(os.path.dirname(f) for f in out.layouts),
                   *(os.path.dirname(os.path.dirname(f)) for f in out.layouts)):
        if os.path.isfile(os.path.join(folder, name)):
            return os.path.join(folder, name)
    return None

def write_measured(m, layout: str, path: str):
    """An oracle's measurement as a file (O5): each connection's ask and what it got, and the name
    of the layout file they belong to."""
    doc = {"measured": os.path.splitext(os.path.basename(layout))[0], "ticks": m.ticks,
           "game": m.game_version,
           "rows": [{"net": r.net, "port": r.port, "role": r.role, "asked": r.asked, "got": r.got}
                    for r in m.rows]}
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")

# TEST: O5 tests/test_atlas_base.py a measurement written to a file is read back by the bundle, for
#       its own layout only
# TEST: V16 tests/test_atlas_cli.py each kind of file is taken for what it is, in any order; one
#       fk does not write is refused with the list of what it takes
