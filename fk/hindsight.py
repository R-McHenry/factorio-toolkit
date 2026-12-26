"""The player's own thoughts, met again when they would help (K39).

A player who has gone wrong knows afterwards what would have told them so. ``hindsight.md`` holds
such thoughts in the player's own words, each with the condition that brings it back. While the
player works, the toolkit keeps a small account of the plays (which save tree, how often it was
taken up again, how long, what changed in the plan) and, when a condition comes to hold, prints
the thought with its numbers under the output of the command just given. That is all it does: it
stops nothing, asks for no answer and leaves the exit code alone.

The file, looked for from the plan's folder upward (or where ``FK_HINDSIGHT`` says; ``off`` keeps
the account and says nothing, for a helper whose player is somebody else)::

    plan: keystone/sketch.py            files whose change means the plan was thought about
    blocks: keystone/modules/*.fk       the sources `makers` counts over

    ## A name
    when: resumes >= 3 and hours >= 2
    > The thought. {resumes} and the other facts stand in braces.

The facts (``FACTS`` has a line for each) compare with ``>= > <= < =`` and a number. A fact that
is counted for each item may name the items it looks at: ``when: left copper-ore iron-ore < 30``.
A thought comes once; it comes again when its number has got twice as bad, or after the condition
has stopped holding and holds anew.

The account is ``.hindsight/`` beside the file: ``state.json``, and the text of each play's plan
as it was last played, from which the next one's changes are read.
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass, field

from .compile.background import alive, read_json, write_json

__all__ = ["Thought", "Notebook", "Book", "parse", "find", "facts", "due", "Watch", "speak",
           "starting", "report",
           "FACTS", "NAME"]

NAME = "hindsight.md"
FACTS = {
    "asked": "1 when the plan about to be played says what it is to find out, in a comment "
             "`# question: ...`; else 0. Looked at as a play starts, and once for each plan",
    "resumes": "how many times this save tree was taken up again since the hand plan last changed",
    "hours": "hours of my time this save tree has played since the hand plan last changed",
    "branch": "percent of all play in the last six hours that went into this save tree",
    "fixes": "for an item: how many times in a row of resumes the plan came back changed in "
             "lines that name it",
    "makers": "for an item: how many blocks make it",
    "left": "for an ore: hours the ground under the drills lasts, at the rate it is mined",
}
PER_ITEM = ("fixes", "makers", "left")
WINDOW_H = 6.0          # `branch` looks this far back
ORE_EVERY_S = 600       # the ground is read at most this often
WORSE = 2.0             # a thought comes again when its number is this many times as bad
_TEST = re.compile(r"(?P<fact>[a-z]+)(?P<items>(?:\s+[a-z][a-z0-9-]*)*)\s*"
                   r"(?P<op>>=|<=|>|<|=)\s*(?P<n>-?\d+(?:\.\d+)?)$")
_OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
        "<": lambda a, b: a < b, "=": lambda a, b: a == b}


@dataclass(frozen=True)
class Test:
    fact: str
    op: str
    n: float
    items: tuple = ()


@dataclass(frozen=True)
class Thought:
    name: str
    when: tuple
    text: str


@dataclass(frozen=True)
class Notebook:
    thoughts: tuple = ()
    plan: tuple = ()
    blocks: tuple = ()
    problems: tuple = ()        # what in the file does not read, a line each


def parse(text: str) -> Notebook:
    """The notebook of a file's text. What does not read is named in ``problems``: a thought is
    never lost silently, and a slip in one takes nothing from the others."""
    settings, out, bad = {"plan": (), "blocks": ()}, [], []
    name, when, said = None, None, []

    def close():
        if name is None:
            return
        if not when:
            bad.append(f"{name}: no `when:` line that reads")
        elif not said:
            bad.append(f"{name}: no thought (lines that begin with >)")
        else:
            out.append(Thought(name, when, " ".join(" ".join(said).split())))
    for k, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            close()
            name, when, said = line[3:].strip(), None, []
        elif name is None:
            m = re.match(r"(plan|blocks):\s*(.*)$", line)
            if m:
                settings[m[1]] = tuple(m[2].split())
        elif line.startswith("when:"):
            tests = []
            for part in re.split(r"\s+and\s+", line[5:].strip()):
                m = _TEST.match(part.strip())
                if m is None or m["fact"] not in FACTS:
                    bad.append(f"line {k}: {part.strip()!r} is no condition; the facts are "
                               + ", ".join(FACTS))
                    tests = []
                    break
                items = tuple(m["items"].split())
                if items and m["fact"] not in PER_ITEM:
                    bad.append(f"line {k}: {m['fact']} is not counted for each item")
                    tests = []
                    break
                tests.append(Test(m["fact"], m["op"], float(m["n"]), items))
            when = tuple(tests)
        elif line.startswith(">"):
            said.append(line[1:].strip())
    close()
    return Notebook(tuple(out), settings["plan"], settings["blocks"], tuple(bad))


def find(*folders) -> str | None:
    """The player's hindsight file: the one ``FK_HINDSIGHT`` names, else the first met going up
    from each folder in turn."""
    named = os.environ.get("FK_HINDSIGHT")
    if named and named != "off":
        return os.path.abspath(named) if os.path.exists(named) else None
    for d in folders:
        d = os.path.abspath(d)
        while True:
            if os.path.exists(os.path.join(d, NAME)):
                return os.path.join(d, NAME)
            up = os.path.dirname(d)
            if up == d:
                break
            d = up
    return None


@contextmanager
def _alone(path):
    """One process at a time on the account; a lock nobody gives back is taken after a while."""
    lock = os.path.join(os.path.dirname(path), ".hindsight", "lock")
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    until = time.time() + 5
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except FileExistsError:
            if time.time() > until:
                break
            time.sleep(0.02)
    try:
        yield
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


@dataclass
class Book:
    """A hindsight file and the account beside it."""
    path: str
    notes: Notebook = field(default_factory=Notebook)
    state: dict = field(default_factory=dict)

    @classmethod
    def open(cls, path: str) -> "Book":
        with open(path, encoding="utf-8") as f:
            notes = parse(f.read())
        b = cls(path, notes)
        b.state = read_json(b._file("state.json")) or {}
        for k, v in (("trees", {}), ("plays", []), ("said", {}), ("ore", {})):
            b.state.setdefault(k, v)
        return b

    @property
    def root(self) -> str:
        return os.path.dirname(self.path)

    def _file(self, name) -> str:
        return os.path.join(self.root, ".hindsight", name)

    def save(self):
        write_json(self._file("state.json"), self.state)

    def _files(self, patterns) -> list:
        return sorted({p for w in patterns
                       for p in glob.glob(os.path.join(self.root, w), recursive=True)})

    def thinking(self) -> str:
        """What the hand plan's files say now, as one key: a new key means they changed."""
        h = hashlib.sha256()
        for p in self._files(self.notes.plan):
            with open(p, "rb") as f:
                h.update(f.read())
        return h.hexdigest()[:16]

    # -- the account of plays

    def began(self, folder: str, plan: str, text: str, now: float) -> str:
        """A play starts: a new save tree, until it says that it resumed."""
        tree = f"{time.time_ns()}-{os.getpid()}"
        self.state["trees"][tree] = dict(folder=os.path.abspath(folder), plan=plan, began=now,
                                         thinking=self.thinking(), resumes=0, seconds=0.0,
                                         fixes={})
        self.state["plays"].append(dict(tree=tree, pid=os.getpid(), start=now, end=None))
        self._keep_text(tree, text)
        self._trim(now)
        self.save()
        return tree

    def resumed(self, tree: str, text: str, now: float) -> str:
        """The play that began as ``tree`` took up a checkpoint: it goes on with the last tree of
        its plan in its folder, if there is one."""
        trees = self.state["trees"]
        me = trees.get(tree)
        old = [k for k, t in trees.items() if me and k != tree and t["folder"] == me["folder"]
               and t["plan"] == me["plan"]]
        if not old:
            return tree
        last = max(old, key=lambda k: trees[k]["began"])
        t = trees[last]
        if t["thinking"] != me["thinking"]:         # the hand plan was worked on since
            t.update(thinking=me["thinking"], resumes=0, seconds=0.0, fixes={})
        t["resumes"] += 1
        for item in self._named(self._changed(last, text)):
            t["fixes"][item] = t["fixes"].get(item, 0) + 1
        for p in self.state["plays"]:
            if p["tree"] == tree:
                p["tree"] = last
        del trees[tree]
        self._drop_text(tree)
        self._keep_text(last, text)
        self.save()
        return last

    def ended(self, tree: str, now: float):
        for p in self.state["plays"]:
            if p["tree"] == tree and p["end"] is None:
                self._close(p, now)
        self.save()

    def _close(self, p, end):
        p["end"] = max(end, p["start"])
        t = self.state["trees"].get(p["tree"])
        if t:
            t["seconds"] += p["end"] - p["start"]

    def look(self, now: float):
        """Plays whose process is gone without a word ended when they were last seen."""
        for p in self.state["plays"]:
            if p["end"] is None:
                if p.get("pid") and alive(p["pid"]):
                    p["seen"] = now
                else:
                    self._close(p, p.get("seen", p["start"]))

    def _trim(self, now):
        self.state["plays"] = [p for p in self.state["plays"]
                               if p["end"] is None or now - p["end"] < 48 * 3600]
        keep = {p["tree"] for p in self.state["plays"]}
        trees = self.state["trees"]
        for k in [k for k, t in trees.items() if k not in keep and now - t["began"] > 14 * 86400]:
            del trees[k]
            self._drop_text(k)

    def _keep_text(self, tree, text):
        os.makedirs(self._file(""), exist_ok=True)
        with open(self._file(tree + ".plan"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def _drop_text(self, tree):
        try:
            os.remove(self._file(tree + ".plan"))
        except OSError:
            pass

    def _changed(self, tree, text) -> list:
        """The lines of ``text`` that the tree's plan did not have, comments left out."""
        try:
            with open(self._file(tree + ".plan"), encoding="utf-8") as f:
                had = {_bare(x) for x in f}
        except OSError:
            return []
        return [x for x in map(_bare, text.splitlines()) if x and x not in had]

    def _named(self, lines) -> set:
        from .facts.catalog import Catalog
        words = {w for x in lines for w in re.findall(r"[a-z][a-z0-9-]*[a-z0-9]", x)}
        cat = Catalog.load()
        return {w for w in words if cat.is_item(w)}

    def tree_of(self, folder) -> str | None:
        """The save tree last played in a game folder."""
        folder = os.path.abspath(folder)
        mine = [p for p in self.state["plays"]
                if self.state["trees"].get(p["tree"], {}).get("folder") == folder]
        return max(mine, key=lambda p: p["start"])["tree"] if mine else None


def _bare(line: str) -> str:
    return line.split("#", 1)[0].strip()


def question(text: str) -> bool:
    """Whether a plan says what it is to find out: a comment ``question: ...``."""
    return re.search(r"(?mi)#\s*question:\s*\S", text) is not None


def makers(book: Book) -> dict:
    """{item: how many blocks make it}: a block is a file of ``blocks:`` with a machine set to the
    item's recipe, or one that takes a module from such a file."""
    own, takes = {}, {}
    for p in book._files(book.notes.blocks):
        with open(p, encoding="utf-8") as f:
            text = "\n".join(_bare(x) for x in f)
        p = os.path.abspath(p)
        own[p] = set(re.findall(r"recipe\s*=\s*([a-z][a-z0-9-]*)", text))
        takes[p] = {os.path.abspath(os.path.join(os.path.dirname(p), q))
                    for q in re.findall(r'from\s+"([^"]+\.fk)"', text)}
    n = {}
    for p, mine in own.items():
        for item in mine.union(*(own.get(q, ()) for q in takes[p])):
            n[item] = n.get(item, 0) + 1
    return n


# ore under the drills of each world, each cell once, as what it gives; and what is mined an hour
_ORE = """local F=game.forces.player for _,s in pairs(game.surfaces) do if not s.platform then
local seen,left={},{} for _,d in pairs(s.find_entities_filtered{type="mining-drill",force=F}) do
local r=d.prototype.get_mining_drill_radius() local b=d.position
local k=(1+F.mining_drill_productivity_bonus)/((d.prototype.resource_drain_rate_percent or 100)/100)
for _,o in pairs(s.find_entities_filtered{type="resource",area={{b.x-r,b.y-r},{b.x+r,b.y+r}}}) do
local c=o.position.x..","..o.position.y if not seen[c] and not o.prototype.infinite_resource then
seen[c]=true left[o.name]=(left[o.name] or 0)+o.amount*k end end end
local st=F.get_item_production_statistics(s) local P=defines.flow_precision_index
for n,a in pairs(left) do local function rate(p) return st.get_flow_count{name=n,category="input",
precision_index=p,count=false}*60 end
rcon.print("ore "..n.." "..s.name.." "..math.floor(a).." "..math.floor(math.max(rate(P.one_hour),
rate(P.ten_hours)))) end end end"""


def read_ore(book: Book, folder: str, now: float) -> dict | None:
    """What is left under the drills, read from the folder's planner if one runs and the last
    reading is old; None where there is nothing new to say."""
    had = book.state["ore"].get(os.path.abspath(folder))
    if had and now - had["at"] < ORE_EVERY_S:
        return None
    if not any(t.fact == "left" for th in book.notes.thoughts for t in th.when):
        return None
    from .planner import game as pgame
    if pgame.running(folder) is None:
        return None
    said = pgame.attach(folder).lua(" ".join(_ORE.split("\n")))
    left = {}
    for m in re.finditer(r"ore (\S+) (\S+) (\d+) (\d+)", str(said)):
        if float(m[4]) > 0:
            left[f"{m[1]} {m[2]}"] = float(m[3]) / float(m[4])
    return dict(at=now, left=left)


def facts(book: Book, folder, now: float) -> dict:
    """The facts now: {fact: number}, and for those counted for each item {fact: {item: number}}."""
    out = {"makers": makers(book)}
    tree = book.tree_of(folder) if folder else None
    if tree is None:
        return out
    t = book.state["trees"][tree]
    fresh = t["thinking"] != book.thinking()        # thought about since: a clean slate
    on = sum(now - p["start"] for p in book.state["plays"] if p["tree"] == tree and p["end"] is None)
    since = now - WINDOW_H * 3600
    spent = {}
    for p in book.state["plays"]:
        s = (p["end"] or now) - max(p["start"], since)
        if s > 0:
            spent[p["tree"]] = spent.get(p["tree"], 0) + s
    out.update(resumes=0 if fresh else t["resumes"], hours=0.0 if fresh else (t["seconds"] + on) / 3600,
               branch=100 * spent.get(tree, 0) / (sum(spent.values()) or 1),
               fixes={} if fresh else dict(t["fixes"]))
    left = {}
    for k, v in (book.state["ore"].get(os.path.abspath(folder)) or {}).get("left", {}).items():
        name = k.split()[0]
        left[name] = min(v, left.get(name, v))
    out["left"] = left
    return out


def _holds(thought: Thought, have: dict):
    """(what the thought's braces stand for, item, how bad) for each way the condition holds."""
    per = next((t for t in thought.when if t.fact in PER_ITEM), None)
    ways = [None]
    if per is not None:
        table = have.get(per.fact) or {}
        ways = sorted(i for i in table if not per.items or i in per.items)
    for item in ways:
        seen = {}
        for t in thought.when:
            v = have.get(t.fact)
            v = (v or {}).get(item) if t.fact in PER_ITEM else v
            if v is None or not _OPS[t.op](v, t.n):
                break
            seen[t.fact] = v
        else:
            first = per or thought.when[0]
            v = seen[first.fact]
            yield seen, item, (v if first.op in (">=", ">") else 1 / max(v, 1e-9)
                               if first.op in ("<", "<=") else 1.0)


def _number(v) -> str:
    return f"{v:.0f}" if v >= 10 or v == int(v) else f"{v:.1f}"


def due(book: Book, have: dict, where: str) -> list:
    """The thoughts to say now, as text, and the account of what was said brought up to date. Of
    one thought that holds for many items only the worst is said."""
    said, out = book.state["said"], []
    for th in book.notes.thoughts:
        if not any(t.fact in have for t in th.when):
            continue
        holds = {f"{th.name}|{item or ''}|{'' if _global(th) else where}": (seen, item, bad)
                 for seen, item, bad in _holds(th, have)}
        mine = f"{th.name}|"
        for k in [k for k in said if k.startswith(mine) and k not in holds
                  and (_global(th) or k.endswith("|" + where))]:
            del said[k]                             # it stopped holding: it may come anew
        new = [(bad, k) for k, (_s, _i, bad) in holds.items()
               if k not in said or bad >= WORSE * said[k]]
        for bad, k in new:
            said[k] = bad
        if new:
            seen, item, _bad = holds[max(new)[1]]
            words = {f: _number(v) for f, v in seen.items()}
            words["item"] = (item or "").replace("-", " ")
            out.append(re.sub(r"\{(\w+)\}", lambda m: words.get(m[1], m[0]), th.text))
    return out


def _global(th: Thought) -> bool:
    """A thought about the blocks alone is the same in every game folder."""
    return all(t.fact == "makers" for t in th.when)


def _silent() -> bool:
    return os.environ.get("FK_HINDSIGHT") == "off"


def _say(texts, out=None) -> list:
    """The thoughts on stderr, so that no output a script reads changes."""
    for text in texts:
        print(f"\n  (hindsight) {text}\n", file=out or sys.stderr, flush=True)
    return texts


def starting(plan: str, text: str, out=None) -> list:
    """As a play is asked for: the thoughts about the plan itself."""
    try:
        path = find(os.path.dirname(os.path.abspath(plan)), os.getcwd())
        if path is None or _silent():
            return []
        with _alone(path):
            book = Book.open(path)
            said = due(book, {"asked": float(question(text))}, os.path.abspath(plan))
            book.save()
        return _say(said, out)
    except Exception:                               # noqa: BLE001 - a thought is never a fault
        return []


def speak(folder, out=None) -> list:
    """After a command that spoke to a game folder: look, and print what is due. Nothing that goes
    wrong here reaches the command."""
    try:
        path = _known(folder)
        if path is None or _silent():
            return []
        now, ore = time.time(), None
        try:
            ore = read_ore(Book.open(path), folder, now)
        except Exception:                           # noqa: BLE001 - a game that does not answer
            pass
        with _alone(path):
            book = Book.open(path)
            if ore:
                book.state["ore"][os.path.abspath(folder)] = ore
            book.look(now)
            said = due(book, facts(book, folder, now), os.path.abspath(folder))
            book.save()
        return _say(said, out)
    except Exception:                               # noqa: BLE001 - a thought is never a fault
        return []


def _link(folder) -> str:
    return os.path.join(os.path.abspath(folder), "plays", "hindsight.json")


def _known(folder) -> str | None:
    """The file a game folder's plays keep their account in, once one has played there."""
    if not folder or os.environ.get("FK_HINDSIGHT") not in (None, "", "off"):
        return None
    path = (read_json(_link(folder)) or {}).get("file")
    return path if path and os.path.exists(path) else None


class Watch:
    """One play, watched from outside: ``heard`` is given each line it prints."""

    def __init__(self, folder: str, plan: str, text: str):
        self.path = self.tree = None
        self.text = text
        try:
            self.path = find(os.path.dirname(plan) if os.path.exists(plan) else folder, os.getcwd())
            if self.path:
                write_json(_link(folder), {"file": self.path})
                with _alone(self.path):
                    self.tree = Book.open(self.path).began(folder, plan, text, time.time())
        except Exception:                           # noqa: BLE001 - a thought is never a fault
            self.tree = None

    def heard(self, line: str):
        if self.tree and line.startswith("play: resumed from checkpoint"):
            try:
                with _alone(self.path):
                    self.tree = Book.open(self.path).resumed(self.tree, self.text, time.time())
            except Exception:                       # noqa: BLE001
                pass

    def ended(self):
        if self.tree:
            try:
                with _alone(self.path):
                    Book.open(self.path).ended(self.tree, time.time())
            except Exception:                       # noqa: BLE001
                pass


def report(folder=None) -> list:
    """The lines of ``fk hindsight``: each thought, its condition, and where its facts stand."""
    path = _known(folder) or find(folder or ".", os.getcwd())
    if path is None:
        return [f"fk hindsight: no {NAME} here or above; `fk help hindsight` says what one holds"]
    now = time.time()
    with _alone(path):
        book = Book.open(path)
        book.look(now)
        book.save()
    if folder is None and book.state["plays"]:
        last = max(book.state["plays"], key=lambda p: p["start"])
        folder = book.state["trees"].get(last["tree"], {}).get("folder")
    have = facts(book, folder, now)
    lines = [path] + ([f"about {folder}"] if folder else [])
    lines += [f"  does not read: {p}" for p in book.notes.problems]
    for th in book.notes.thoughts:
        lines.append(f"\n{th.name}")
        for t in th.when:
            v = have.get(t.fact)
            if isinstance(v, dict):
                worst = sorted(((n, i) for i, n in v.items() if not t.items or i in t.items),
                               reverse=t.op in (">", ">="))[:4]
                at = ", ".join(f"{i} {_number(n)}" for n, i in worst) or "nothing yet"
            else:
                at = "nothing yet" if v is None else _number(v)
            items = "".join(" " + i for i in t.items)
            lines.append(f"  when {t.fact}{items} {t.op} {_number(t.n)}: now {at}")
        lines.append(f"  > {th.text}")
    return lines
