"""fkcore.migrate_frames: ``fk migrate-frames`` (5.1, ISOTROPY-AUDIT step 4), the three readings
that changed so a design turns as one, rewritten so the map stands still.

5.1 reads three things anew, each now a pure turn of the thing's own frame:

- **a single machine** (a Chest, a Pump, an inserter) turns about its origin like any instance
  (``expand.SINGLE_ORIGIN``): ``@(x, y, rot r)`` is the top-left corner of its footprint facing
  north, turned about that point. Before, its turned footprint's top-left tile stood on (x, y);
- **a Stack** grows from its origin along its cells' FAR normal (``elaborate.STACK_VECTOR``):
  cell 0 (or the head) at the origin, whichever way it grows. Before, a Stack growing north or
  west put cell 0 farthest out;
- **a Bus's port letters** are its own (``fragments.BUS_OWN_FRAME``): ``s11`` is the bus's
  right-hand side at any rot. Before, a compass side of the frame it is placed in.

This reads the design the old way, finds every instance whose place or letters the new readings
change, and rewrites its hint (or its ``load=``/``tap=`` letters) on its own source line, in its
own file, so it lays what it laid before. Then it builds the design both ways (paper: elaborate
and place, in a scratch copy) and compares every entity the instances lay: ``still`` when the
map stands still. A hint inside a module body is written once for every instance of the module;
two instances that want different hints (a parametric Stack whose n differs) keep the first, and
a note says so. Pure but for reading files and the scratch copy.
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile
from collections import Counter

from . import elaborate as elabmod
from . import expand, frames, lang, origins, snapshot
from . import fragments as fragmod

__all__ = ["migrate", "old_reading"]

_AT = origins._AT
_LETTERS = re.compile(r"\b(load|tap)=([nesw]\d+(?:\|[nesw]\d+)*)")


class old_reading:
    """``with old_reading():`` the three readings as they were before 5.1."""

    def __enter__(self):
        self.was = (expand.SINGLE_ORIGIN, elabmod.STACK_VECTOR, fragmod.BUS_OWN_FRAME)
        expand.SINGLE_ORIGIN = elabmod.STACK_VECTOR = fragmod.BUS_OWN_FRAME = False
        return self

    def __exit__(self, *exc):
        expand.SINGLE_ORIGIN, elabmod.STACK_VECTOR, fragmod.BUS_OWN_FRAME = self.was
        return False


def _where(files):
    """{module name: the file it is written in} (a factory file imported whole: its body)."""
    where = {}
    for path, f in files.items():
        for name in f.modules:
            where.setdefault(name, path)
    for path, f in files.items():
        for names, rel, _line in f.imports:
            target = os.path.abspath(os.path.join(os.path.dirname(path), rel))
            for name in names:
                if name not in files[target].modules:
                    where.setdefault(name, target)
    return where


def _num(v):
    return origins._num(v)


def _written(inst):
    h = inst.hints or {}
    return h.get("written") or h.get("origin") or h.get("at")


def _wants(flat, cat):
    """{path: ("hint", new (x, y, rot), why) | ("letters", {old: new}, why)} and notes, for
    every instance the 5.1 readings move, read the old way."""
    out, notes = {}, []
    for path in sorted(flat.insts):
        inst = flat.insts[path]
        hint = _written(inst)
        if hint is None:
            continue
        rot = int(hint[2] or 0) % 4 if len(hint) > 2 else 0
        if expand.is_single(inst) and rot:
            frame = expand._own_frame(flat, path, cat, {})
            if frame is None:
                notes.append(f"{path}: a turned single machine whose size isn't known: left as it is")
                continue
            new = expand.origin_hint((hint[0], hint[1], rot), frame)
            out[path] = ("hint", new, "a single machine turns about its origin")
        elif path in flat.stacks and flat.stack_grow.get(path) in ("n", "w"):
            _cell, n, _head = flat.stacks[path]
            first = flat.insts.get(f"{path}/0")
            if first is None or first.size is None:
                notes.append(f"{path}: a Stack whose cell has no size: left as it is")
                continue
            head = f"{path}/head" in flat.insts
            dx, dy = elabmod.stack_shift(flat.stack_grow[path], n, tuple(first.size), head)
            tx, ty = frames.Rigid(rot).vec(dx, dy)
            new = (expand._clean(hint[0] + tx), expand._clean(hint[1] + ty), rot)
            if path in getattr(flat, "_auto_n", ()):
                notes.append(f"{path}: n=auto, moved for the n it has now ({n}); since 5.1 a "
                             "Stack's cell 0 stays put whatever n becomes")
            out[path] = ("hint", new, f"a Stack growing {flat.stack_grow[path]} grows from its "
                                      "origin")
        elif inst.kind == "Bus" and rot:
            if inst.conns:
                if rot == 2:
                    notes.append(f"{path}: a connection-list Bus at rot 2: its staircases stood "
                                 "on its own south side and now stand on its own north side "
                                 "(its left as it runs): turn it, or give it load=/tap= letters")
                continue
            letters = {}
            for kind in ("load", "tap"):
                raw = inst.params.get(kind) or []
                for word in raw if isinstance(raw, list) else [raw]:
                    w = str(word)
                    if w and w[0] in "nesw":
                        with old_reading():
                            letters[w] = fragmod.bus_side(w[0], rot) + w[1:]
            if any(a != b for a, b in letters.items()):
                out[path] = ("letters", letters, "a Bus's port letters are its own")
    return out, notes


def _paper(root, cat, layout):
    """Every entity the instances lay, as a Counter of (name, x, y, dir), and every instance's
    placed box, as ("box", path, x0, y0, x1, y1): elaborate and place."""
    flat = elabmod.elaborate_file(root, cat, layout=layout)
    lay, _notes = expand.expand_factory(flat, cat, previous=layout)
    got = Counter((e.name, float(e.x), float(e.y), (e.dir or 0) % 16)
                  for e in lay.entities.values())
    for path in flat.insts:
        try:
            b = expand.placed_box(flat, lay, path, cat)
        except Exception:                    # noqa: BLE001 - a box the layout can't know
            b = None
        if b is not None:
            got[("box", path) + tuple(float(v) for v in b)] += 1
    return got


MARK = "# fk 5.1 frames: hints as 5.1 reads them (fk migrate-frames)"


def migrate(roots, cat, layouts=None, check=True):
    """-> ({file: new text} for the files that change, notes). ``roots``: a factory's .fk, or
    several (a game folder's), read together so a file they share is rewritten once; a file of
    modules only is read by placing each of its modules (``_modules_only``). ``layouts``: {root:
    its .fkp} (for Literals). ``check``: build each root both ways and say whether the map
    stands still (one note each, ``check: ...``). A file that carries ``MARK`` was migrated
    already: the run refuses (a second run would move what the first kept still). Every file
    changed gets ``MARK`` as its last line."""
    if isinstance(roots, str):
        roots = [roots]
    layouts = layouts or {}
    files, notes, ok = {}, [], []
    for root in roots:
        try:
            files.update(origins._files(root))
        except (OSError, lang.FkSyntaxError) as exc:
            notes.append(f"{os.path.basename(root)}: not read ({exc})")
            continue
        ok.append(root)
    roots = ok
    done = sorted(p for p in files if MARK in snapshot.read(p))
    if done:
        raise ValueError(f"{', '.join(os.path.basename(p) for p in done)}: migrated already "
                         f"({MARK!r}): nothing is read twice")
    edits, synths = {}, {}
    for root in roots:
        me = os.path.abspath(root)
        try:
            if elabmod._body_written(files[me].body):
                more = _collect(me, cat, layouts.get(root), files, edits)
            else:
                more, synths[me] = _modules_only(me, cat, files, edits)
        except elabmod.ElabError as exc:
            more = [f"not read ({exc}): its hints are left as they are"]
        notes += [f"{os.path.basename(me)}: {n}" for n in more]
    for path in sorted(files):                       # every file read, libraries included
        try:
            more = _loose(path, cat, files, edits)
        except elabmod.ElabError as exc:
            more = [f"its modules that need parameters not read ({exc})"]
        notes += [f"{os.path.basename(path)}: {n}" for n in more]
    texts, more = _apply(edits)
    notes += more
    texts = {p: t.rstrip("\n") + "\n" + MARK + "\n" for p, t in texts.items()
             if t != snapshot.read(p)}
    if check:
        for root in roots:
            me = os.path.abspath(root)
            notes.append(f"{os.path.basename(me)}: "
                         + _still(me, cat, layouts.get(root), files, texts, synths.get(me)))
    return texts, notes


def _collect(root, cat, layout, files, edits, rename=None):
    """Read ``root`` the old way and add each rewrite to ``edits`` {(file, line, name, what):
    (new, path, why)}; -> notes. ``rename`` maps a scratch copy's paths to the real ones."""
    where = _where(origins._files(root))
    with old_reading():
        flat = elabmod.elaborate_file(root, cat, layout=layout)
        wants, notes = _wants(flat, cat)
    for path, (what, new, why) in sorted(wants.items()):
        inst = flat.insts[path]
        if "/" in path:
            parent = flat.insts.get(path.rsplit("/", 1)[0])
            src = where.get(parent.module) if parent is not None else None
        else:
            src = os.path.abspath(root)
        src = (rename or {}).get(src, src)
        if src is None or src not in files:
            notes.append(f"{path}: written in no file this run reads (a generated module, or "
                         "the scratch design): left as it is")
            continue
        key = (src, inst.line, path.rsplit("/", 1)[-1], what)
        if key in edits and edits[key][0] != new:
            notes.append(f"{path}: wants {_show(what, new)} but {edits[key][1]} (the same line) "
                         f"wants {_show(what, edits[key][0])}: the first is written")
            continue
        edits.setdefault(key, (new, path, why))
    return notes


def _apply(edits):
    """{file: its text with ``edits`` made}, notes (one per rewrite)."""
    out, notes = {}, []
    for (src, line, _name, what), (new, path, why) in sorted(edits.items()):
        lines = out.get(src)
        if lines is None:
            lines = out[src] = snapshot.read(src).split("\n")
        text = lines[line - 1]
        where = f"{os.path.basename(src)}:{line} {path}"
        if what == "hint":
            hits = list(_AT.finditer(text))
            if len(hits) != 1:
                notes.append(f"{where}: the line has {len(hits)} @(x, y) hints: left as it is")
                continue
            m = hits[0]
            rot = f", rot {m.group(3)}" if m.group(3) is not None else ""
            old = f"@({m.group(1)}, {m.group(2)}{rot})"
            lines[line - 1] = (text[:m.start()] + f"@({_num(new[0])}, {_num(new[1])}{rot})"
                               + text[m.end():])
            if lines[line - 1] != text:
                notes.append(f"{where}: {old} -> @({_num(new[0])}, {_num(new[1])}{rot}) ({why})")
        else:
            def sub(m):
                return f"{m.group(1)}=" + "|".join(new.get(w, w) for w in m.group(2).split("|"))
            got = _LETTERS.sub(sub, text)
            if got == text:
                notes.append(f"{where}: no load=/tap= letters on the line: left as it is")
                continue
            lines[line - 1] = got
            notes.append(f"{where}: " + ", ".join(f"{a} -> {b}" for a, b in sorted(new.items())
                                                  if a != b) + f" ({why})")
    return {src: "\n".join(lines) for src, lines in out.items()}, notes


def _copy(files, texts=None):
    """A scratch copy of ``files`` (with ``texts`` in place of theirs, and the .json beside
    them) -> (folder, base): each file at its path relative to ``base``, their common folder."""
    base = os.path.commonpath([os.path.dirname(p) for p in files])
    tmp = tempfile.mkdtemp(prefix="fk-migrate-frames-")
    for d in sorted({os.path.dirname(p) for p in files}):
        # the folder whole (a Literal's blueprint, captured\, a cut's data), but no build output
        shutil.copytree(d, os.path.join(tmp, os.path.relpath(d, base)), dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("out", ".git", "__pycache__", "*.fkp",
                                                      "*.terrain.json"))
    for p in files:
        dst = os.path.join(tmp, os.path.relpath(p, base))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write((texts or {}).get(p, snapshot.read(p)))
    return tmp, base


_SYNTH = "_fk_migrate_frames_.fk"


def _modules_only(root, cat, files, edits):
    """A file of module definitions only (a library): each module whose parameters all have
    defaults is placed once at (0, 0) by a scratch design beside it (a copy), which is read; the
    rewrites are this file's and its imports'. A module that needs parameters is named in a
    note: it is migrated with the design that places it. -> (notes, the scratch design's
    text, or None)."""
    f = files[root]
    ready = [n for n, m in sorted(f.modules.items()) if all(q.default is not None for q in m.params)]
    notes = [f"{n}: needs parameters ({', '.join(q.name for q in m.params if q.default is None)}): "
             "migrated with the design that places it" for n, m in sorted(f.modules.items())
             if n not in ready]
    if not ready:
        return notes + ["no module of this file places without parameters: nothing read"], None
    body = (f'import {", ".join(ready)} from "{os.path.basename(root)}"\n'
            + "".join(f"m{k} = {n} @(0, 0)\n" for k, n in enumerate(ready)))
    mine = origins._files(root)
    tmp, base = _copy(mine)
    try:
        synth = os.path.join(tmp, os.path.relpath(os.path.dirname(root), base), _SYNTH)
        with open(synth, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        rename = {os.path.join(tmp, os.path.relpath(p, base)): p for p in mine}
        rename = {os.path.abspath(k): v for k, v in rename.items()}
        notes += _collect(synth, cat, None, files, edits, rename)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return notes, body


_NAME = re.compile(r"\s*([A-Za-z_][\w-]*)\s*=")


def _loose(path, cat, files, edits):
    """The instances a module that needs parameters holds, read one by one: each turned one and
    each Stack is placed alone on a scratch copy of its file, its own line as written less the
    parameters it takes from the module (``x=$p``: they don't move it), and read the old way; its
    rewrite goes on its own line. A Stack whose ``n``, ``cell`` or ``head`` is a parameter is
    left to the design that places the module, which gets the same rewrite. -> notes."""
    f = files[path]
    text = snapshot.read(path).split("\n")
    picks, notes = [], []
    for mname, mod in sorted(f.modules.items()):
        if all(q.default is not None for q in mod.params):
            continue
        for inst in mod.insts:
            at = (inst.hints or {}).get("at")
            if at is None:
                continue
            rot = int(at[2] or 0) % 4 if len(at) > 2 else 0
            if inst.kind != "Stack" and not rot:
                continue
            src = (text[inst.line - 1] if 0 < inst.line <= len(text) else "").split("#", 1)[0]
            m = _NAME.match(src)
            line = None if m is None or m.group(1) != inst.name else _without_params(src[m.end():])
            if line is None or "$" in line:
                notes.append(f"{mname}.{inst.name} (line {inst.line}): its place depends on the "
                             "module's parameters: migrated with the design that places it")
                continue
            picks.append((inst, mname, line))
    if not picks:
        return notes
    mine = origins._files(path)
    for inst, mname, line in picks:
        tmp, base = _copy(mine)
        try:
            here = os.path.join(tmp, os.path.relpath(path, base))
            with open(here, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(f"\n_mf ={line}\n")
            with old_reading():
                flat = elabmod.elaborate_file(here, cat)
                wants, _more = _wants(flat, cat)
        except elabmod.ElabError as exc:
            notes.append(f"{mname}.{inst.name} (line {inst.line}): not read alone ({exc}): "
                         "migrated with the design that places it")
            continue
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        got = wants.get("_mf")
        if got is None:
            continue
        what, new, why = got
        key = (path, inst.line, inst.name, what)
        if key in edits and edits[key][0] != new:
            notes.append(f"{mname}.{inst.name}: read alone it wants {_show(what, new)}, but a "
                         f"design wants {_show(what, edits[key][0])}: the design's is written")
            continue
        edits.setdefault(key, (new, f"{mname}.{inst.name}", why + "; read alone"))
    return notes


_PARAM = re.compile(r"\s*,?\s*([A-Za-z_][\w-]*)\s*=\s*\$[\w\[\]-]+")


#: what a parameter taken from the module stands as when its line is read alone: none of these
#: changes a machine's footprint, only what it makes or carries
_STANDIN = {"fluid": "water", "recipe": "iron-gear-wheel", "item": "iron-plate",
            "items": "iron-plate", "resource": "iron-ore", "plate": "iron-plate",
            "ore": "iron-ore", "fuel": "coal"}


def _without_params(rest):
    """An instance line's text after ``name =`` with the parameters it takes from its module
    (``key=$p``) left out, or stood in for (``_STANDIN``) where the kind needs one; None when
    ``n``, ``cell`` or ``head`` is one (they move it)."""
    if any(m.group(1) in ("n", "cell", "head") for m in _PARAM.finditer(rest)):
        return None

    def sub(m):
        key = m.group(1)
        lead = "," if m.group(0).lstrip().startswith(",") else ""
        return f"{lead} {key}={_STANDIN[key]}" if key in _STANDIN else ""
    out = _PARAM.sub(sub, rest)
    return out.replace("<, ", "<").replace("<,", "<").replace("<>", "")


def _show(what, v):
    if what == "hint":
        return f"@({_num(v[0])}, {_num(v[1])}, rot {v[2]})"
    return ", ".join(f"{a} -> {b}" for a, b in sorted(v.items()))


def _still(root, cat, layout, files, texts, synth=None):
    """One line: whether ``root`` read the old way and rewritten (``texts``) read the new way
    lays the same entities and instance boxes (scratch copies of every file; ``synth``: the
    scratch design that places a library's modules)."""
    try:
        got = []
        for new in (False, True):
            tmp, base = _copy(files, texts if new else None)
            try:
                path = os.path.join(tmp, os.path.relpath(root, base))
                if synth is not None:
                    path = os.path.join(os.path.dirname(path), _SYNTH)
                    with open(path, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(synth)
                if new:
                    got.append(_paper(path, cat, layout))
                else:
                    with old_reading():
                        got.append(_paper(path, cat, layout))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        before, after = got
    except Exception as exc:                 # noqa: BLE001 - the check says it could not run
        return f"check: not run ({type(exc).__name__}: {exc})"
    if before == after:
        boxes = sum(1 for k in after if k[0] == "box")
        return (f"check: still: the {sum(after.values()) - boxes} entities and {boxes} instance "
                "boxes lie where they lay")
    lost, new = before - after, after - before
    show = ", ".join(f"{k[1]} at {k[2]},{k[3]}" if k[0] == "box" else f"{k[0]} at {k[1]},{k[2]}"
                     for k in sorted(lost, key=str)[:4])
    return (f"check: MOVED: {sum(lost.values())} entities lie elsewhere ({show}"
            f"{' ...' if len(lost) > 4 else ''}); {sum(new.values())} new places")
