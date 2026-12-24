"""A bundle: the folder of JSON a page reads, made from files and kept as they are (V10, V12).

``Bundle(folder, inputs).refresh()`` writes the map, the ground, the play and the manifest at once,
and asks for the blocks' figures; each block's files follow as it is judged (``take``), so a base
can be looked at while it is worked out. ``refresh`` again after an input changed writes the files
that come out otherwise, and no other.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time

from ..facts.catalog import Catalog
from ..report import Misuse
from . import base, work
from .block import plain, stand
from .inputs import Inputs
from .sources import find, named_by
from .tables import Folder, Place, Words, dumps

__all__ = ["Bundle", "FORMAT", "write_map"]

FORMAT = 1
STORE = "store"
_COLUMNS = ("key", "name", "box", "at", "d", "net", "attrs", "block", "paste", "tick", "built")

NO_LIVE = {"part": "live", "why": "no reading was given",
           "how": "fk read X0,Y0,X1,Y1 -o reading.json, then name the file"}
NO_PLAY = {"part": "play", "why": "no play's record was given",
           "how": "name the game's folder, or its plays/NAME.jsonl"}
NO_GROUND = {"part": "ground", "why": "no terrain file was given",
             "how": "fk terrain read X0,Y0,X1,Y1 -o ground.txt, then name the file"}


def write_map(folder: Folder, rel: str, surface: str, rows, catalog, *, gone=False) -> dict:
    """A surface's rows as columns. Returns ``{entities, box}``."""
    names, nets, attrs, blocks, pastes = Words(), Words(), Words(), Words(), Words()
    c = {k: [] for k in _COLUMNS + (("gone",) if gone else ())}
    for r in rows:
        box = r.box
        if box is None:
            box = list(catalog.box(r.name, (r.x, r.y), 0)) if catalog.has_entity(r.name) \
                else [r.x, r.y, r.x, r.y]
        c["key"].append(r.key)
        c["name"].append(names(r.name))
        c["box"] += box
        c["at"] += [r.x, r.y]
        c["d"].append(-1 if r.d is None else r.d)
        c["net"].append(nets(r.net))
        c["attrs"].append(attrs(r.attrs or None))
        c["block"].append(blocks(r.block.id if r.block is not None else None))
        c["paste"].append(pastes(r.paste or None))
        c["tick"].append(-1 if r.tick is None else r.tick)
        c["built"].append(-1 if r.built is None else r.built)
        if gone:
            c["gone"].append(r.gone)
    b = c["box"]
    box = [min(b[0::4]), min(b[1::4]), max(b[2::4]), max(b[3::4])] if b else None
    folder.put(rel, {
        "surface": surface, "n": len(rows), "box": box,
        "dict": {"names": [{"name": n, "kind": catalog.kind(n) if catalog.has_entity(n) else None}
                           for n in names.rows], "nets": nets.rows, "attrs": attrs.rows,
                 "blocks": blocks.rows, "pastes": pastes.rows}, **c})
    return {"entities": len(rows), "box": box, "names": names.rows}


def _file_word(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text).strip("_.") or "block"


class Bundle:
    """``inputs``: an ``Inputs``. ``research``: the force of the layouts that do not say theirs.
    ``workers``: how many processes judge blocks at once. ``told`` is called with no arguments
    whenever files changed. ``given``: {a layout file: its analysis} for the layouts a script
    holds with their designs (``block.analyse``); nothing is read again for them."""

    def __init__(self, folder: str, inputs: Inputs, *, title: str | None = None, research=None,
                 workers: int | None = None, told=None, given=None):
        self.out, self.inputs, self.title = Folder(folder), inputs, title
        self.name = os.path.basename(self.out.path)
        self.research, self.told = research, told or (lambda: None)
        self.given = {os.path.abspath(p): doc for p, doc in (given or {}).items()}
        self.catalog = Catalog.load()
        self.layouts = base.Layouts(self.catalog)
        self.store = self.out.full(STORE)
        if workers is None:                         # the computer has other work too
            workers = max(1, min(6, (os.cpu_count() or 4) // 4))
        self.pool = work.Pool(self.store, workers, self._judged)
        self.lock = threading.RLock()
        self.play = self.earlier = self._sig = self._map_sig = self._read_sig = None
        self._again = False
        self.grounds, self.readings = [], []
        self.blocks, self.groups, self.rows, self.man = [], {}, {}, {}
        self.asked = {}                             # job key -> its group
        self.failed = {}                            # job key -> why it has no result
        self._found = {}
        self._begun = threading.Condition(self.lock)

    # -- what it is made from --------------------------------------------------------------------

    def _signature(self) -> list:
        out = []
        for p in self.inputs.files():
            try:
                st = os.stat(p)
                out.append((p, st.st_mtime_ns, st.st_size))
            except OSError:
                out.append((p, 0, 0))
        return out

    def _sources_now(self) -> list:
        """The sources the blocks were judged from: one that changed is judged again."""
        out = []
        for p in sorted({p for g in self.groups.values() for p in g.get("reads", ())}):
            try:
                st = os.stat(p)
                out.append((p, st.st_mtime_ns, st.st_size))
            except OSError:
                out.append((p, 0, 0))
        return out

    def stale(self) -> bool:
        """Whether a file it was made from changed since the last ``refresh``."""
        with self.lock:
            return self._sig is None or (self._signature(), self._sources_now()) != self._sig

    def _resolve(self, said: str):
        """The layout file a paste's words name, as the plan's folder has it, or the folders of
        layouts that were given."""
        if said in self._found:
            return self._found[said]
        rel = said.replace("\\", "/")
        near = []
        if self.inputs.plan:
            near.append(os.path.dirname(self.inputs.plan))
        for f in self.inputs.folders:
            near += [f, os.path.dirname(f)]
        near += [os.path.dirname(f) for f in self.inputs.layouts] + [os.getcwd()]
        got = rel if os.path.isabs(rel) and os.path.isfile(rel) else None
        for folder in near:
            p = os.path.join(folder, *rel.split("/"))
            if got is None and os.path.isfile(p):
                got = p
        if got is None:
            want = os.path.basename(rel)
            got = next((p for p in self.inputs.layout_files() if os.path.basename(p) == want), None)
        self._found[said] = got and os.path.abspath(got)
        return self._found[said]

    # -- the whole ---------------------------------------------------------------------------------

    def refresh(self):
        """Write what the inputs now say. Blocks whose figures are not kept are asked for."""
        with self.lock:
            sig = self._signature()
            before = dict(self.man)
            self._found = {}
            self.layouts.look()
            self._read_play()
            now = {p: s for p, *s in sig}
            i = self.inputs
            # a map is made of everything but the play's figures over time and the readings
            things = [now.get(p) for p in (i.record, *i.layout_files(), *i.sources, *i.grounds)]
            acts = [len(self.play.actions), sum(a["built"] is not None for a in self.play.actions)] \
                if self.play is not None else None
            of_map = [things, acts, not i.record and not i.layout_files() and
                      [now.get(p) for p in i.readings]]
            if of_map != self._map_sig:
                self._read_readings()
                self._map()
            else:
                if [now.get(p) for p in i.readings] != self._read_sig:
                    self._read_readings()
                self.man = {**before, "live": [], "missing": []}
            self._ground()
            self._play()
            if of_map != self._map_sig or self._sources_now() != (self._sig or (0, 0))[1] \
                    or self._again:
                self._again = False
                self._blocks()
            self._live()
            from .facts import facts
            self.man["facts"] = self.out.put("facts.json", facts(self.names))
            self._write_manifest(before)
            self._sweep()
            self._map_sig, self._read_sig = of_map, [now.get(p) for p in i.readings]
            self._sig = (sig, self._sources_now())
        self.told()

    def _read_play(self):
        if self.inputs.play:
            if self.play is None:
                from .play import Earlier, Play
                self.play, self.earlier = Play(self.inputs.play), Earlier(self.inputs.play)
            self.play.more()

    def _read_readings(self):
        from ..game.reading import load
        self.readings = [load(p) for p in self.inputs.readings]

    def _map(self):
        i = self.inputs
        files = i.layout_files()
        from ..terrain.file import load as load_ground
        self.grounds = [load_ground(p) for p in i.grounds]
        usual = self.grounds[0].surface if self.grounds else "nauvis"
        blocks, self.apart = [], set()              # apart: the maps of one layout each
        if i.record:
            from ..game.record import FILE, load
            folder, name = os.path.split(i.record)
            if name != FILE:
                raise Misuse(f"atlas: a game's record is named {FILE}, in the game's folder")
            by_name = {}
            for f in files:
                by_name.setdefault(named_by(f), []).append(f)
            surfaces, blocks = base.from_record(load(folder), self.layouts, by_name, self._resolve,
                                                self.play, self.earlier)
        elif self.play is not None and not i.layouts:
            surfaces, blocks = base.from_play(self.play, self.layouts, self._resolve, usual)
        elif files:
            surfaces, blocks = base.from_layouts(i.layouts or files, self.layouts, usual, self.play)
            self.apart = set(surfaces) - {usual}
        elif self.readings:
            surfaces = base.from_reading(self.readings[0], self.catalog)
        elif self.grounds:
            surfaces = {}
        else:
            raise Misuse("atlas: nothing was named", advice="fk atlas FILE ... (fk help atlas)")
        past = {}
        for s, rows in surfaces.items() if i.record else ():
            past[s] = base.replaced(rows, self.catalog)
            some = {id(r) for r in past[s]}
            surfaces[s] = [r for r in rows if id(r) not in some]
        surfaces = {s: rows for s, rows in surfaces.items() if rows}
        for g in self.grounds:
            surfaces.setdefault(g.surface, [])
        self._name(blocks)
        self.blocks, self.rows = blocks, surfaces
        self.man = {
            "atlas": FORMAT, "name": self.name, "title": self.title or self.name, "made": None,
            "fk": _version(), "facts": "facts.json", "play": None, "surfaces": [], "blocks": [],
            "live": [], "missing": []}
        self.row_at, self.names, self._served, self._designs, self._poles = {}, set(), {}, {}, {}
        for s in sorted(surfaces, key=lambda s: -len(surfaces[s])):
            rows = surfaces[s]
            rel = f"map/{_file_word(s)}.json"
            got = write_map(self.out, rel, s, rows, self.catalog)
            self.names.update(got["names"])
            self.row_at[s] = {(r.x, r.y, r.name): n for n, r in enumerate(rows)}
            self.man["surfaces"].append({"name": s, "entities": got["entities"], "box": got["box"],
                                         "map": rel, "ground": None, "past": None})
        if self.play is not None:
            known = {s: rows + past.get(s, []) for s, rows in surfaces.items()}
            for s, rows in base.gone(known, self.play, self.layouts, self._resolve, usual).items():
                past.setdefault(s, []).extend(rows)
        for s, rows in past.items():
            rows.sort(key=lambda r: (r.tick or 0, r.y, r.x, r.name))
            row = next((m for m in self.man["surfaces"] if m["name"] == s), None)
            if row is not None and rows:
                row["past"] = f"past/{_file_word(s)}.json"
                self.names.update(write_map(self.out, row["past"], s, rows, self.catalog,
                                            gone=True)["names"])

    @staticmethod
    def _name(blocks):
        """An id for every block: its layout's file name, with its place where two share it."""
        taken = set()
        for b in sorted(blocks, key=lambda b: (b.place != (0, 0, 0), b.word, b.surface, b.place)):
            got = _file_word(b.word)
            if got.lower() in taken:
                x, y, rot = b.place
                got = f"{got}_at_{x}_{y}" + (f"_r{rot}" if rot else "")
            if got.lower() in taken:
                got = f"{got}_{_file_word(b.surface)}"
            n, first = 2, got
            while got.lower() in taken:
                got, n = f"{first}_{n}", n + 1
            taken.add(got.lower())
            b.id = got

    def _ground(self):
        from .ground import ground
        for t in self.grounds:
            for row in self.man["surfaces"]:
                if not row["ground"] and (row["name"] == t.surface or row["name"] in self.apart):
                    row["ground"] = self.out.put(f"ground/{_file_word(t.surface)}.json", ground(t))
        if not self.grounds:
            self.man["missing"].append(NO_GROUND)

    def _play(self):
        if self.play is None:
            self.man["missing"].append(NO_PLAY)
            return
        plan = None
        if self.inputs.plan:
            with open(self.inputs.plan, encoding="utf-8") as f:
                plan = f.read()
        else:
            self.man["missing"].append({"part": "plan", "why": "the play's plan was not found",
                                        "how": "name the .plan file"})
        self.man["play"] = self.out.put("play.json", self.play.doc(plan))

    def _live(self):
        from .live import live
        if not self.readings:
            self.man["missing"].append(NO_LIVE)
        for r in sorted(self.readings, key=lambda r: r.tick):
            rows = self.row_at.get(r.surface)
            if rows is None:
                self.man["missing"].append({
                    "part": "live", "why": f"the reading at tick {r.tick} is of {r.surface}, which "
                    "the map does not hold", "how": "name the record or the layouts of it"})
                continue
            rel = f"live/{r.tick}.json"
            if any(row["file"] == rel for row in self.man["live"]):
                rel = f"live/{r.tick}_{_file_word(r.surface)}_{len(self.man['live'])}.json"
            self.man["live"].append({"tick": r.tick, "surface": r.surface,
                                     "file": self.out.put(rel, live(r, rows, len(rows)))})

    # -- the blocks ------------------------------------------------------------------------------------

    def _blocks(self):
        """A manifest row for each block, and the jobs that fill them."""
        extent = {}
        self._measured = [work._sha(p) for p in self.inputs.measured]
        for s, rows in self.rows.items():
            for r in rows:
                if r.block is None:
                    continue
                e = extent.setdefault(r.block.id, [0, None, set()])
                e[0] += 1
                b = r.box or (r.x, r.y, r.x, r.y)
                e[1] = list(b) if e[1] is None else [min(e[1][0], b[0]), min(e[1][1], b[1]),
                                                     max(e[1][2], b[2]), max(e[1][3], b[3])]
                e[2].add(r.net)
        self.blocks = [b for b in self.blocks if b.id in extent]
        self.lines, groups, alone = {}, {}, []
        for b in sorted(self.blocks, key=lambda b: b.id):
            n, box, nets = extent[b.id]
            row = self.lines[b.id] = {
                "id": b.id, "surface": b.surface, "entities": n, "nets": len(nets - {None}),
                "verdict": None, "box": box, "design": None, "rates": None, "lanes": None,
                "cover": None, "state": "none", "file": self._said(b.file) if b.file else None}
            if b.file is None:
                row["why"] = f"no layout file of the paste {b.by} is at hand"
                row["how"] = "name the folder its .fkp file is in"
                continue
            if any(b.place):
                row["place"] = list(b.place)
            if b.file in self.given:
                from ..layout.made import Made, read as made_of
                alone.append({"job": None, "blocks": [b], "state": "waiting", "reads": [],
                              "made": made_of(b.file) or Made("")})
                continue
            made, why = find(b.file, self.inputs.sources)
            if made is None:
                row["why"] = why
                self._plain(b, row)
                continue
            key = (made.source, json.dumps(made.params, sort_keys=True, default=str), made.module,
                   made.research, made.edited, b.surface, b.place)
            groups.setdefault(key, (made, []))[1].append(b)
        old, self.groups, self.asked = self.groups, {}, {}
        for (made, blocks) in groups.values():
            from ..layout.made import read
            job = work.Job(made, [b.file for b in blocks], any(read(b.file) for b in blocks),
                           self.research if self.research is not None else self._played())
            # one job at two places is two groups of blocks
            g = {"job": job, "blocks": blocks, "made": made, "state": "waiting",
                 "reads": [made.source, *(old.get(blocks[0].id) or {}).get("reads", ())]}
            self.groups[blocks[0].id] = g
            self.asked.setdefault(job.key, []).append(g)
        for g in alone:
            self.groups[g["blocks"][0].id] = g
            self._fill(g, self.given[g["blocks"][0].file])
        self.pool.forget(set(self.asked))
        waiting = []
        for g in self.groups.values():
            if g["job"] is not None and not self._kept(g):
                waiting.append(g)
        for g in waiting:
            for b in g["blocks"]:
                row = self.lines[b.id]
                row["state"] = "waiting"
                self._plain(b, row)
        # the smallest first: most of the map has its figures soonest
        waiting.sort(key=lambda g: sum(self.lines[b.id]["entities"] for b in g["blocks"]))
        self.pool.ask([g["job"] for g in waiting])

    def _played(self):
        """The research of a layout that does not state its own: what the play had done of what
        changes a hand (F2), so a block is judged again only when a hand changes."""
        from ..force import that_count
        done = self.play.research() if self.play is not None else ()
        return that_count(done) if done else None

    def _said(self, path):
        home = os.path.dirname(self.inputs.plan) if self.inputs.plan else os.getcwd()
        try:
            rel = os.path.relpath(path, home)
        except ValueError:
            return path.replace("\\", "/")
        return (path if rel.startswith("..") else rel).replace("\\", "/")

    def _rows_of(self, b, entities) -> list:
        at, spot = self.row_at[b.surface], Place(*b.place)
        return [at.get((*spot.cell(x, y), name), -1) for _k, name, x, y, *_ in entities]

    def _plain(self, b, row):
        """What the layout alone tells: its instances, its wires, its areas."""
        doc = plain(self.layouts.layout(b.file), self.catalog)
        got = stand(doc, self._rows_of(b, self.layouts.entities(b.file)), Place(*b.place))
        row["design"] = self.out.put(f"blocks/{b.id}/design.json", {"block": b.id, **got["design"]})
        row["cover"] = self.out.put(f"blocks/{b.id}/cover.json", {"block": b.id, **got["cover"]})

    def _elsewhere(self, g, left) -> list:
        """Where each piece a design's layouts leave out is, if anywhere: ``row``, the map's piece of
        that name on its cell, of another paste; or ``layout``, a layout of the same design that has
        it and was not pasted here."""
        first, out = g["blocks"][0], []
        if left and not self._designs:
            for f in self.inputs.layout_files():
                self._designs.setdefault(named_by(f), []).append(f)
        mine = {b.file for b in g["blocks"]}
        kin = [f for f in self._designs.get(named_by(first.file), ()) if f not in mine] if left else ()
        at, spot = self.row_at[first.surface], Place(*first.place)
        for e in left:
            row = at.get((*spot.cell(*e["at"]), e["name"]))
            piece = (e["key"], e["name"], *e["at"])
            if row is not None:
                out.append({"row": row})
                continue
            file = next((f for f in kin if piece in self.layouts.pieces(f)), None)
            out.append({"layout": self._said(file)} if file else {})
        return out

    def _around(self, surface) -> str:
        """One word for the poles and roboports of a surface: they say which findings of a block
        hold there."""
        if surface not in self._poles:
            some = [(r.x, r.y, r.name) for r in self.rows[surface]
                    if self.catalog.has_entity(r.name)
                    and self.catalog.kind(r.name) in ("electric-pole", "roboport")]
            self._poles[surface] = hashlib.sha256(json.dumps(some).encode()).hexdigest()[:24]
        return self._poles[surface]

    def _mark(self, g) -> str:
        """Everything a group's files are made from beside its result: where its rows are, and
        the surface's poles."""
        b = g["blocks"][0]
        some = [[x.id, self._rows_of(x, self.layouts.entities(x.file))] for x in g["blocks"]]
        text = json.dumps([g["job"].key, b.place, some, self._measured, FORMAT,
                           self._around(b.surface)])
        return hashlib.sha256(text.encode()).hexdigest()[:24]

    def _kept(self, g) -> bool:
        """Fill a group's rows from a kept result; False where it is not there or is stale."""
        key = g["job"].key
        first = g["blocks"][0]
        mark, path = self._mark(g), os.path.join(self.store, f"{first.id}.last")
        if key in self.failed:
            self._fill(g, {"design": None, "why": self.failed[key], "reads": []})
            return True
        try:
            with open(path, encoding="utf-8") as f:
                last = json.load(f)
        except (OSError, ValueError):
            last = None
        if last and last["mark"] == mark and all(work._sha(p) == sha for p, sha in last["reads"]) \
                and all(os.path.exists(self.out.full(p)) for p in last["files"]) \
                and self._elsewhere(g, last["left"]) == last["elsewhere"]:
            g["state"], g["reads"] = "ready", [p for p, _sha in last["reads"]]
            for b in g["blocks"]:
                self.lines[b.id].update(last["lines"][b.id])
            return True
        doc = work.read(self.store, key)
        if doc is None:
            return False
        self._fill(g, doc)
        lines = {b.id: {k: v for k, v in self.lines[b.id].items()
                        if k not in ("id", "surface", "entities", "box")} for b in g["blocks"]}
        files = sorted({v for row in lines.values() for k, v in row.items()
                        if k in ("design", "rates", "lanes", "cover") and v})
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"mark": mark, "reads": doc["reads"], "lines": lines, "files": files,
                       **g.get("lack", {"left": [], "elsewhere": []})}, f)
        return True

    def _fill(self, g, doc):
        """A job's result into the rows and files of its blocks."""
        g["reads"] = [p for p, _sha in doc.get("reads", ())] or g["reads"]
        blocks = g["blocks"]
        first, ids = blocks[0], [b.id for b in blocks]
        if doc.get("design") is None:
            g["state"] = "none"
            for b in blocks:
                row = self.lines[b.id]
                row.update(state="none", why=doc["why"])
                self._plain(b, row)
            return
        got = stand(doc, self._rows_of(first, doc["entities"]), Place(*first.place))
        left = doc["design"]["left_out"]
        g["lack"] = {"left": left, "elsewhere": self._elsewhere(g, left)}
        for e, where in zip(got["design"]["left_out"], g["lack"]["elsewhere"]):
            e.update(where)
        if got["rates"] is not None:
            self._measure(got["rates"], g["blocks"])
            if sum(b.surface == first.surface for b in self.blocks) > len(blocks):
                rows = self.rows[first.surface]
                if first.surface not in self._served:
                    self._served[first.surface] = base.Served(rows, self.catalog)
                served = self._served[first.surface]
                got["rates"]["findings"] = [f for f in got["rates"]["findings"]
                                            if served.holds(f, rows)]
        files = {k: self.out.put(f"blocks/{first.id}/{k}.json", {"block": first.id, **got[k]})
                 if got[k] is not None else None for k in ("design", "rates", "lanes", "cover")}
        made = g["made"]
        research = g["job"].research if g["job"] is not None else made.research
        said = {"source": self._said(made.source) if made.source else None, "params": made.params,
                "module": made.module, "research": research, "edited": made.edited or None,
                "differs": doc.get("differs") or None, "absent": doc["absent"] or None,
                "left_out": g["lack"]["elsewhere"].count({}) or None,
                "why": doc["why"], "how": doc.get("how")}
        g["state"] = "ready"
        for b in blocks:
            row = self.lines[b.id]
            row.update(files, state="ready", **{k: v for k, v in said.items() if v is not None})
            if len(ids) > 1:
                row["with"] = [i for i in ids if i != b.id]
            if got["rates"] is not None:
                row["verdict"], row["nets"] = got["rates"]["verdict"], len(got["rates"]["nets"])

    def _measure(self, rates, blocks):
        """The rates a test game measured, by port and role, where they are of one of ``blocks``
        (a file that does not say whose they are is taken for any)."""
        files = {os.path.splitext(os.path.basename(b.file))[0] for b in blocks if b.file}
        got = {}
        for p in self.inputs.measured:
            with open(p, encoding="utf-8") as f:
                doc = json.load(f)
            if isinstance(doc, dict) and doc["measured"] not in files:
                continue
            for r in doc if isinstance(doc, list) else doc["rows"]:
                got[r["port"], r["role"]] = r["got"]
        if got:
            for c in rates["connections"]:
                c["measured"] = got.get((c["name"], c["role"]))

    def _judged(self, key, seconds):
        """A job is done: called from a thread of the pool."""
        with self.lock:
            if seconds is None:
                self.failed[key] = "judging it ended its process"
            for g in self.asked.get(key, ()):
                if not self._kept(g):               # its source changed as it was judged
                    self._sig, self._again = None, True
            if self._sig is not None:           # the files it read are known now, not changed
                had = {r[0] for r in self._sig[1]}
                new = [r for r in self._sources_now() if r[0] not in had]
                self._sig = (self._sig[0], sorted(self._sig[1] + new))
            if self.asked.get(key):
                self._write_manifest(self.man)
            if not any(r["state"] == "waiting" for r in self.lines.values()):
                self._sweep()                   # what waiting blocks had that share files now
            self._begun.notify_all()
        self.told()

    # -- the manifest --------------------------------------------------------------------------------

    def _write_manifest(self, before):
        man = self.man
        man["blocks"] = [self.lines[b] for b in sorted(self.lines)]
        man["missing"] = [m for m in man["missing"] if m["part"] not in ("rates", "blocks")]
        man["missing"] += self._lacking()
        man["made"] = before.get("made")
        text = dumps(man)
        if before.get("made") is None or self.out.changed or text != dumps(before):
            man["made"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        self.out.put("manifest.json", man)

    def _lacking(self) -> list:
        rows = list(self.lines.values())
        if not rows and any(self.rows.values()):
            return [{"part": "blocks", "why": "a reading alone has no design",
                     "how": "name the layouts it was pasted from, or the game's folder"}]
        out, by = [], {}
        for r in rows:
            if r["state"] != "waiting" and r["rates"] is None:
                by.setdefault((r.get("how") or "", _kind_of(r.get("why") or "")), []).append(r)
        for (how, _w), some in sorted(by.items(), key=lambda e: -len(e[1])):
            who = some[0]["id"] if len(some) == 1 else f"{len(some)} of {len(rows)} blocks"
            out.append({"part": "rates", "why": f"{who}: {some[0].get('why') or 'not judged'}",
                        "how": how or "name its source, or compile it again with this fk",
                        "blocks": [r["id"] for r in some]})
        return out

    def _sweep(self):
        """Take away the files the manifest does not name: a block that is gone leaves none."""
        man = self.man
        keep = {"manifest.json", man["facts"], man["play"], *(r["file"] for r in man["live"])}
        for s in man["surfaces"]:
            keep |= {s["map"], s["ground"], s["past"]}
        for r in man["blocks"]:
            keep |= {r[k] for k in ("design", "rates", "lanes", "cover")}
        for part in ("map", "past", "ground", "blocks", "live"):
            top = self.out.full(part)
            for folder, _dirs, files in os.walk(top, topdown=False):
                for f in files:
                    rel = os.path.relpath(os.path.join(folder, f), self.out.path).replace("\\", "/")
                    if rel not in keep and rel.endswith(".json"):
                        self.out.drop(rel)
                try:
                    os.rmdir(folder)                # only an empty one goes
                except OSError:
                    pass

    # -- waiting ---------------------------------------------------------------------------------------

    def progress(self) -> dict:
        with self.lock:
            states = [r["state"] for r in self.lines.values()]
            now = [g["blocks"][0].id for k in list(self.pool.now) for g in self.asked.get(k, ())]
            return {"done": sum(s != "waiting" for s in states),
                    "waiting": sum(s == "waiting" for s in states), "now": sorted(now)}

    def want(self, block: str):
        """Judge this block next."""
        with self.lock:
            for g in self.groups.values():
                if g["job"] is not None and any(b.id == block for b in g["blocks"]):
                    self.pool.front(g["job"].key)

    def wait(self, seconds: float | None = None) -> bool:
        """Until every block has its figures. False when ``seconds`` went by first."""
        end = None if seconds is None else time.monotonic() + seconds
        while True:
            with self.lock:
                if not any(r["state"] == "waiting" for r in self.lines.values()):
                    return True
                stale = self._sig is None
                if not stale:
                    self._begun.wait(0.5)
            if stale:
                self.refresh()
            if end is not None and time.monotonic() > end:
                return False

    def close(self):
        self.pool.close()


def _kind_of(why: str) -> str:
    """A reason without the names in it: blocks that lack their figures for one reason."""
    return re.sub(r"[\w./\\:-]*[./\\_0-9][\w./\\:-]*", "*", why)[:60]


def _version() -> str:
    from .. import __version__
    return __version__

# TEST: V10 tests/test_atlas_base.py the manifest names every file and every part that is missing
# TEST: V12 tests/test_atlas_base.py a second refresh writes nothing; a changed input changes its
#       own files only; a block that is gone leaves no file
