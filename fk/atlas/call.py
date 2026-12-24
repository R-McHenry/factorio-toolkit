"""``atlas``: the bundle as one call (V10), for a make script and for ``fk atlas``."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

from ..report import Misuse, Result
from .inputs import Inputs, sort

__all__ = ["atlas", "Atlas", "open_bundle", "place_of", "summary", "serve", "start"]


@dataclass(frozen=True)
class Atlas(Result):
    """A bundle that was written: its folder, its blocks and what it lacks, as its manifest has
    them, its size in bytes."""
    path: str = ""
    blocks: tuple = ()
    missing: tuple = ()
    size: int = 0


def place_of(inputs: Inputs) -> str:
    """Where a bundle goes when nothing says: a game folder's own ``atlas``, else ``atlas/NAME`` in
    the ``out`` folder beside what was named."""
    if inputs.game:
        return os.path.join(inputs.game, "atlas")
    first = os.path.abspath(inputs.first)
    if os.path.isdir(first):
        folder, name = first, os.path.basename(first)
        if name == "out":
            name = os.path.basename(os.path.dirname(first)) or name
    else:
        folder = os.path.dirname(first)
        name = os.path.splitext(os.path.basename(first))[0]
        if name.endswith(".jsonl"):
            name = name[:-6]
    if os.path.basename(folder) != "out":
        folder = os.path.join(folder, "out")
    return os.path.join(folder, "atlas", name)


def open_bundle(paths, out=None, **more):
    """A ``Bundle`` of the files named, not yet written."""
    from .bundle import STORE, Bundle
    inputs = paths if isinstance(paths, Inputs) else sort(paths)
    folder = os.path.abspath(out or place_of(inputs))
    if os.path.isdir(folder) and os.listdir(folder) and not any(
            os.path.exists(os.path.join(folder, n)) for n in ("manifest.json", STORE)):
        raise Misuse(f"atlas: {folder} holds other files", advice="-o DIR names a folder of its own")
    return Bundle(folder, inputs, **more)


def summary(b) -> tuple:
    """What a bundle holds, in a few lines."""
    man = b.man
    n = sum(s["entities"] for s in man["surfaces"])
    states = [r["state"] for r in man["blocks"]]
    maps = [s["name"] for s in man["surfaces"]]
    where = ", ".join(maps[:4]) + (f" and {len(maps) - 4} more maps" if len(maps) > 4 else "")
    said = f"atlas {man['title']}: {n} entities on {where}"
    if states:
        said += f", {len(states)} block{'s' if len(states) > 1 else ''}"
        waiting = states.count("waiting")
        none = sum(r["rates"] is None for r in man["blocks"]) - waiting
        some = [f"{waiting} to judge"] * bool(waiting) + [f"{none} without figures"] * bool(none)
        said += f" ({', '.join(some)})" if some else ""
    return (said, *lacks(b))


def lacks(b, *parts) -> tuple:
    """A line for each part a bundle does not have (of ``parts``, where some are named)."""
    return tuple(f"no {m['part']}: {m['why']}. {m['how']}" for m in b.man["missing"]
                 if not parts or m["part"] in parts)


def _size(folder) -> int:
    from .bundle import STORE
    out = 0
    for at, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != STORE]
        out += sum(os.path.getsize(os.path.join(at, f)) for f in files)
    return out


def atlas(*paths, out: str | None = None, design=None, layout=None, table=None, judged=None,
          routed=None, title: str | None = None, research=None, workers: int | None = None) -> Atlas:
    """Write the bundle a page reads (V10), whole: every block is judged when it returns.

    ``paths`` are what ``fk atlas`` takes: sources, layouts, a game folder, a play's record, a
    reading, a terrain file. A script that holds a ``design`` and its ``layout`` gives them, and what
    it has of the steps on them (``table``, ``judged``, ``routed``): they are taken as they are, a
    design the script changed among them.
    """
    from .bundle import STORE
    given = {}
    inputs = sort(paths) if paths else Inputs()
    if (design is None) != (layout is None):
        raise Misuse("atlas: a design and its layout are given together",
                     advice="atlas(design=d, layout=layout, ...)")
    if layout is not None:
        from ..compile.context import out_dir
        from ..compile.write import write_layout
        from .block import analyse
        name = layout.name or design.name or "design"
        out = out or (None if paths else os.path.join(out_dir(), "atlas", name))
        folder = os.path.abspath(out or place_of(inputs))
        file = os.path.join(folder, STORE, f"{name}.fkp")
        write_layout(layout, file)
        doc = analyse(design, layout, table, judged=judged, routed=routed)
        doc.pop("lists", None)
        given[file] = doc
        inputs.layouts.append(file)
        out = folder
    b = open_bundle(inputs, out, title=title, research=research, workers=workers, given=given)
    try:
        b.refresh()
        b.wait()
    finally:
        b.close()
    size = _size(b.out.path)
    lines = (*summary(b), f"{size / 1e6:.1f} MB in {b.out.path}")
    return Atlas(path=b.out.path, blocks=tuple(b.man["blocks"]), missing=tuple(b.man["missing"]),
                 size=size, lines=lines)

def serve(paths, out=None, *, page: str, port: int | None = None, title=None, research=None,
          workers=None, show: bool = True, say=print) -> Result:
    """Write the bundle, serve it with the page and open it; it runs until it is stopped. The
    page opens as soon as there is a map, and each block's figures follow."""
    import webbrowser
    from .serve import Server, running
    inputs = sort(paths)
    folder = os.path.abspath(out or place_of(inputs))
    for s in running():                         # two that write one folder would undo each other
        if os.path.normcase(s["bundle"]) == os.path.normcase(folder):
            if show:
                webbrowser.open(s["url"])
            return Result(lines=(f"{s['url']}  serves {folder} already (fk atlas stop "
                                 f"{s['port']} ends it)",))
    b = open_bundle(inputs, folder, title=title, research=research, workers=workers)
    s = Server(b, page, port=port, say=say)
    try:
        b.refresh()
        s.start()
        for line in summary(b):
            say(line)
        say(f"{s.url}  (it runs until Ctrl-C, or fk atlas stop {s.port})")
        if show:
            webbrowser.open(s.url)
        began, left = time.time(), [b.progress()["waiting"]]

        def moved(now):
            if left[0] and not now["waiting"]:
                say(f"every block is judged, {time.time() - began:.0f} s after the page opened")
                for line in lacks(b, "rates"):
                    say(line)
            left[0] = now["waiting"]
        s.moved = moved
        s.run()
    except KeyboardInterrupt:
        pass
    finally:
        s.close()
    return Result(lines=("atlas: stopped",))


def start(args, paths, out=None, seconds: float = 60.0) -> Result:
    """``serve`` in a process of its own, with no console window. Returns once its page can be
    opened, with what it has said."""
    from ..compile.background import spawn
    from .bundle import STORE
    from .serve import running
    folder = os.path.abspath(out or place_of(sort(paths)))
    log = os.path.join(folder, STORE, "atlas.log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    p = spawn(["atlas", *(a for a in args if a != "--background")], log, mode="w")
    end = time.monotonic() + seconds
    while time.monotonic() < end and p.poll() is None and not any(s["pid"] == p.pid
                                                                 for s in running()):
        time.sleep(0.1)
    if p.poll() is None:
        time.sleep(0.2)                         # its first lines
    with open(log, encoding="utf-8", errors="replace") as f:
        lines = tuple(f.read().splitlines())
    if p.poll() not in (None, 0):
        raise Misuse("\n".join(lines) or f"atlas: it ended with exit code {p.poll()}")
    return Result(lines=lines)

# TEST: V10 tests/test_atlas_base.py a script's own design and layout make a block with no source
#       read again
