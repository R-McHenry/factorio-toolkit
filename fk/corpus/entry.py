"""A corpus entry: a design, its layout and its score (C1, C2, C4).

An entry is a folder: its source (``design.fk``), its scored layout (``layout.fkp``), its
build script where it has one, and ``entry.txt``, a list of lines:

    source design.fk              the design (a path inside the folder)
    layout layout.fkp             the routed layout its score was measured on
    script build.py               its build script, where it has one
    research none                 the force it is built and measured for (F2): none, all, or
                                  technology names, NAME,NAME (required: never assumed)
    round 2                       the round it passed at (C6)
    game 2.1.27                   the game version it was measured on (C3)
    digest 3f2a...                the digest of its source when it was last saved (C4)
    own PORT RATE                 one line for each Lua-mode figure (O7)
    score PORT SHARE              one line for each consumer end: what the routed layout
                                  carried in the oracle over its own figure (C1); the least
                                  of them is the entry's score
    reason DATE | what | why      one line for each change, newest last (C4)

Blank lines and ``#`` comments are free.
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, replace

from ..report import Misuse

__all__ = ["Entry", "entries", "load", "save", "root", "digest_of", "ENTRY_FILE"]

ENTRY_FILE = "entry.txt"


@dataclass(frozen=True)
class Entry:
    name: str
    source: str                     # the path of its .fk
    layout: str | None              # the path of its scored .fkp, None until scored
    script: str | None = None       # its build script, where it has one
    round: int | None = None        # the round it passed at (C6)
    own: tuple = ()                 # ((port, items per second), ...): its Lua-mode figures (O7)
    game_version: str = ""          # the version it was measured on (C3)
    reasons: tuple = ()             # ((date, what changed, why), ...) (C4)
    digest: str = ""                # the digest of ``source`` as last saved (C4)
    research: str = ""              # the force's research (F2): "none", "all" or "a,b"
    #: ((port, share), ...): each consumer end's share of its own figure, as last measured (C1)
    scores: tuple = ()

    @property
    def least(self) -> float | None:
        """The entry's score: the least of its ends' shares (C1); None: never scored."""
        return min(s for _p, s in self.scores) if self.scores else None


def root() -> str:
    """The folder that holds the shipped entries: ``corpus`` beside the package."""
    return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "corpus")


def digest_of(path: str) -> str:
    """The digest of a source file's text (C4: a changed design needs a reason)."""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()[:16]
    except OSError:
        return ""


def entries(root_folder: str | None = None) -> tuple:
    """Every entry of the corpus, by name."""
    base = root_folder or root()
    if not os.path.isdir(base):
        return ()
    out = []
    for name in sorted(os.listdir(base)):
        folder = os.path.join(base, name)
        if os.path.isfile(os.path.join(folder, ENTRY_FILE)):
            out.append(load(folder))
    return tuple(out)


def load(folder: str) -> Entry:
    """The entry of a folder, from its ``entry.txt``."""
    folder = os.path.abspath(folder)
    path = os.path.join(folder, ENTRY_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise Misuse(f"corpus: no {ENTRY_FILE} in {folder}") from None
    f = {"source": None, "layout": None, "script": None, "round": None, "game": "",
         "digest": "", "research": ""}
    own, reasons, scores = [], [], []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word, _, rest = line.partition(" ")
        rest = rest.strip()
        if word in ("source", "layout", "script", "game", "digest"):
            f[word] = rest
        elif word == "research":
            from ..force import research_of
            try:
                research_of(rest.replace(" ", ","))
            except Misuse as err:
                raise Misuse(f"{path}:{n}: {err}") from None
            f["research"] = ",".join(rest.replace(",", " ").split())
        elif word == "round":
            try:
                f["round"] = int(rest)
            except ValueError:
                raise Misuse(f"{path}:{n}: round is a whole number, got {rest!r}") from None
        elif word == "own":
            parts = rest.split()
            if len(parts) != 2:
                raise Misuse(f"{path}:{n}: own is `own PORT RATE`")
            own.append((parts[0], float(parts[1])))
        elif word == "score":
            parts = rest.split()
            try:
                scores.append((parts[0], float(parts[1])))
                if len(parts) != 2:
                    raise ValueError
            except (ValueError, IndexError):
                raise Misuse(f"{path}:{n}: score is `score PORT SHARE`") from None
        elif word == "reason":
            parts = [p.strip() for p in rest.split("|")]
            if len(parts) != 3:
                raise Misuse(f"{path}:{n}: reason is `reason DATE | what | why`")
            reasons.append(tuple(parts))
        else:
            raise Misuse(f"{path}:{n}: no word {word!r} in an entry")
    if not f["source"]:
        raise Misuse(f"{path}: an entry names its source")
    if not f["research"]:
        raise Misuse(f"{path}: an entry states the force it is built and measured for (F2): "
                     "a line `research none`, `research all` or `research NAME,NAME`")

    def at(p):
        return os.path.join(folder, p) if p else None
    return Entry(name=os.path.basename(folder), source=at(f["source"]), layout=at(f["layout"]),
                 script=at(f["script"]), round=f["round"], own=tuple(own),
                 game_version=f["game"], reasons=tuple(reasons), digest=f["digest"],
                 research=f["research"], scores=tuple(scores))


def _rel(folder, path):
    return os.path.relpath(path, folder).replace(os.sep, "/") if path else None


def text_of(entry: Entry, folder: str) -> str:
    """The text of ``entry.txt`` for an entry."""
    out = [f"source {_rel(folder, entry.source)}"]
    if entry.layout:
        out.append(f"layout {_rel(folder, entry.layout)}")
    if entry.script:
        out.append(f"script {_rel(folder, entry.script)}")
    if entry.research:
        out.append(f"research {entry.research}")
    if entry.round is not None:
        out.append(f"round {entry.round}")
    if entry.game_version:
        out.append(f"game {entry.game_version}")
    if entry.digest:
        out.append(f"digest {entry.digest}")
    out += [f"own {p} {r:g}" for p, r in entry.own]
    out += [f"score {p} {round(s, 4):g}" for p, s in entry.scores]
    out += [f"reason {d} | {w} | {y}" for d, w, y in entry.reasons]
    return "\n".join(out) + "\n"


def save(entry: Entry, folder: str):
    """Write an entry. A change to its design, asks or round needs a reason (C4)."""
    # TEST: C4 saving a changed design, ask or round with no new reason is refused
    folder = os.path.abspath(folder)
    here = digest_of(entry.source)
    if os.path.isfile(os.path.join(folder, ENTRY_FILE)):
        old = load(folder)
        changed = [what for what, differs in (
            ("its design", bool(old.digest) and old.digest != here),
            ("its asks", bool(old.own) and old.own != entry.own),
            ("its round", old.round is not None and old.round != entry.round)) if differs]
        if changed and len(entry.reasons) <= len(old.reasons):
            raise Misuse(f"corpus {entry.name}: {' and '.join(changed)} changed with no new "
                         "reason; add (date, what, why) to the entry's reasons (C4)")
    os.makedirs(folder, exist_ok=True)
    out = replace(entry, digest=here)
    path = os.path.join(folder, ENTRY_FILE)
    text = text_of(out, folder)
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            text = _with_comments(text, f.read())
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return out


def _with_comments(new: str, old: str) -> str:
    """``new`` with the ``#`` lines of ``old`` kept: each comment block stays before the line it
    stood before (the same line, else the first line of the same word), and a block that had
    nothing after it stays at the end."""
    blocks, pending = {}, []
    for raw in old.splitlines():
        line = raw.strip()
        if line.startswith("#"):
            pending.append(raw.rstrip())
        elif line:
            if pending:
                blocks.setdefault(line, []).extend(pending)
                pending = []
    tail = pending
    lines = [ln for ln in new.splitlines()]
    first_of = {}
    for ln in lines:
        first_of.setdefault(ln.partition(" ")[0], ln)
    placed, out = {}, []
    for anchor, block in blocks.items():
        key = anchor if anchor in lines else first_of.get(anchor.partition(" ")[0])
        if key is None:
            tail = block + tail
        else:
            placed.setdefault(key, []).extend(block)
    for ln in lines:
        out += placed.pop(ln, [])
        out.append(ln)
    out += tail
    return "\n".join(out) + "\n"
