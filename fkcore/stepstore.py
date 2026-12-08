"""fkcore.stepstore: a build's step results, saved as each step returns and found again by the
content of the step's inputs (SPEC B17). ``fkcore.script`` is its one user.

A step's **key** is a hash chain: the build's base key (``base_key``: everything the build reads
that is not a step's result) hashed with each step run so far, by name and arguments. Two builds
that read the same inputs and ran the same steps with the same arguments reach the same key, and
the second takes the first's saved result instead of running the step.

What is hashed, value by value:

- the toolkit's own code and the data it ships (every file under ``fkcore/``), so a result is
  never taken across a change of the toolkit;
- the source: every ``.fk``, ``.surface``, ``.json`` and ``.model.py`` under the game folder
  (``out/`` apart), by its bytes. A netlist (``elaborate.Flat``) has no serialisation of its own;
  it is a function of these files, the catalog and the step's arguments, and is keyed by them;
- the committed layouts: every ``.fkp`` beside the source, by its text (a layout's canonical
  form is its ``.fkp`` text); not read by a fresh build, and not hashed for one;
- what the game can build (``out/avail.json``) and the learned-machines overlay, by their bytes;
- the force's hands (the ``Force`` the script gave, or ``out/force.json`` when the reader is
  left to find them);
- the environment switches that change a result (``FK_PACK``, ``FK_LEARNED``, ``FK_NEGOTIATE``,
  ``FK_LANE_HUB``, ``FK_LANE_LATER``); ``FK_NATIVE`` is not one: the kernel and the Python search
  give the same result by contract;
- whether the build is fresh, its ``stop_on`` set and the compiled store it names.

The route step's own stores are not in the key (SPEC U1: a warm store and an empty one give the
same result): ``out/compiled``, and the nets' files under ``out/design``. The net files are also
where a player's holds and seeds live, so a saved route result is taken only when ``out/design``
is as the route step found it or as it left it (``design_hash``); a file changed there since is
a miss.

A record holds the step's summary line, every file the step wrote under ``out/`` (its report,
its checkpoint, the route step's net files) and beside the source (``write_layout``'s ``.fkp``),
and the build's state as the step left it. Taking a record puts the files back and the state in
place. Records live in ``out/steps/``; the newest ``KEEP`` of each step are kept.
"""
from __future__ import annotations

import hashlib
import os
import pickle
import zlib

#: records kept per step name
KEEP = 4
FOLDER = "steps"
#: environment switches that change what a build lays
ENV = ("FK_PACK", "FK_LEARNED", "FK_NEGOTIATE", "FK_LANE_HUB", "FK_LANE_LATER")
SOURCE_EXT = (".fk", ".surface", ".json", ".model.py")
#: never part of a record: the store itself, and the timings (a clock's)
_NOT_KEPT = (FOLDER + os.sep, "timings.txt")

_code = None


def _sha(*parts):
    h = hashlib.sha1()
    for p in parts:
        b = p if isinstance(p, bytes) else str(p).encode("utf-8")
        h.update(str(len(b)).encode() + b":" + b)
    return h.hexdigest()


def _file(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha1(fh.read()).hexdigest()
    except OSError:
        return "-"


def code_key():
    """The toolkit's code and the data it ships (every file under ``fkcore/``, compiled Python
    apart), hashed once a process."""
    global _code
    if _code is None:
        here = os.path.dirname(os.path.abspath(__file__))
        rows = []
        for base, dirs, files in os.walk(here):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for f in sorted(files):
                if not f.endswith((".pyc", ".pyo")):
                    p = os.path.join(base, f)
                    rows.append(os.path.relpath(p, here).replace(os.sep, "/") + " " + _file(p))
        _code = _sha(*rows)
    return _code


def tree_key(root, ext, skip=("out",)):
    """Every file under ``root`` whose name ends in ``ext``, by path and bytes."""
    rows = []
    for base, dirs, files in os.walk(root):
        if base == root:
            dirs[:] = [d for d in dirs if d not in skip]
        dirs.sort()
        for f in sorted(files):
            if f.endswith(ext):
                p = os.path.join(base, f)
                rows.append(os.path.relpath(p, root).replace(os.sep, "/") + " " + _file(p))
    return _sha(*rows)


def base_key(root, *, fresh, force, stop_on=(), compiled=None):
    """The build's inputs that are not a step's result (the module's docstring lists them)."""
    out = os.path.join(root, "out")
    learned = os.environ.get("FK_LEARNED") or os.path.join(out, "learned.json")
    return _sha(
        code_key(), tree_key(root, SOURCE_EXT),
        "fresh" if fresh else tree_key(root, (".fkp",)),
        _file(os.path.join(out, "avail.json")), _file(learned),
        repr(force) if force is not None else "file " + _file(os.path.join(out, "force.json")),
        *[f"{k}={os.environ.get(k, '')}" for k in ENV],
        ",".join(sorted(stop_on)), compiled or "")


def step_key(prev, cmd, args):
    return _sha(prev, cmd, *args)


def design_hash(root):
    """The nets' files under ``out/design``, by path and bytes."""
    return tree_key(os.path.join(root, "out", "design"), (""), skip=())


def stat_tree(root):
    """{path relative to ``root``: (size, mtime_ns)} of every file under ``out/`` (the store and
    the timings apart) and every ``.fkp`` beside the source."""
    got = {}
    out = os.path.join(root, "out")
    for base, dirs, files in os.walk(out):
        if base == out:
            dirs[:] = [d for d in dirs if d != FOLDER]
        for f in files:
            p = os.path.join(base, f)
            rel = os.path.relpath(p, root)
            if os.path.relpath(p, out).startswith(_NOT_KEPT):
                continue
            try:
                st = os.stat(p)
            except OSError:
                continue
            got[rel] = (st.st_size, st.st_mtime_ns)
    for f in os.listdir(root):
        if f.endswith(".fkp"):
            st = os.stat(os.path.join(root, f))
            got[f] = (st.st_size, st.st_mtime_ns)
    return got


def written(root, before, after):
    """{relative path: bytes} of the files that are new or changed between two ``stat_tree``s."""
    got = {}
    for rel, st in after.items():
        if before.get(rel) != st:
            with open(os.path.join(root, rel), "rb") as fh:
                got[rel] = fh.read()
    return got


class Store:
    """The records of one game folder (``<root>/out/steps``)."""

    def __init__(self, root):
        self.root = root
        self.folder = os.path.join(root, "out", FOLDER)

    def _path(self, cmd, key):
        return os.path.join(self.folder, f"{cmd}-{key[:20]}.rec")

    def get(self, cmd, key):
        """The record saved under ``key``, or None (none, or one that does not read)."""
        try:
            with open(self._path(cmd, key), "rb") as fh:
                rec = pickle.loads(zlib.decompress(fh.read()))
        except (OSError, zlib.error, pickle.PickleError, EOFError, AttributeError, ImportError,
                IndexError, ValueError):
            return None
        return rec if rec.get("key") == key else None

    def put(self, cmd, key, rec):
        os.makedirs(self.folder, exist_ok=True)
        rec = dict(rec, key=key)
        path = self._path(cmd, key)
        with open(path + ".part", "wb") as fh:
            fh.write(zlib.compress(pickle.dumps(rec, protocol=5), 1))
        os.replace(path + ".part", path)
        mine = sorted((f for f in os.listdir(self.folder)
                       if f.startswith(cmd + "-") and f.endswith(".rec")),
                      key=lambda f: os.stat(os.path.join(self.folder, f)).st_mtime_ns)
        for f in mine[:-KEEP]:
            try:
                os.remove(os.path.join(self.folder, f))
            except OSError:
                pass

    def restore(self, rec):
        """Put a record's files back where the step wrote them."""
        for rel, data in rec["files"].items():
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
