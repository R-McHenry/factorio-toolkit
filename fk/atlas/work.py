"""Blocks judged apart from the page: a job each, several processes, results kept (V15).

A **job** is one design and the layouts of it that stand together: a script may write one design
as several files, and what one of them makes another carries away, so they are judged as one.
Its result is a file of its own, named by everything it was made from; a later run takes it as
it is while none of that changed.

The processes are ``python -m fk.atlas.work``: a job's words come in as a line of JSON, and a
line goes out when its file is written. They run below the computer's other work.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

__all__ = ["Job", "Pool", "read", "run"]

FORM = 2                                # of the kept results; one made in another form is remade


def _sha(path: str) -> str | None:
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


class Job:
    """One design (``made``) with its layout files, in a set order."""

    def __init__(self, made, layouts, sure: bool, research=None):
        self.made, self.layouts = made, tuple(sorted(os.path.abspath(p) for p in layouts))
        self.sure = sure                # the layouts themselves name the design (L6)
        self.research = made.research if made.research is not None else research
        self._key = None

    def words(self) -> dict:
        m = self.made
        r = self.research
        return {"source": m.source, "params": m.params, "module": m.module,
                "research": r if r is None or isinstance(r, str) else list(r),
                "layouts": self.layouts, "sure": self.sure}

    @property
    def key(self) -> str:
        """The name of its result: the job's words, its layouts' text and the toolkit's version."""
        if self._key is None:
            from ..compile.content import code_key
            text = json.dumps([FORM, code_key(), self.words(), [_sha(p) for p in self.layouts]],
                              sort_keys=True, default=str)
            self._key = hashlib.sha256(text.encode()).hexdigest()[:24]
        return self._key


def _path(store: str, key: str) -> str:
    return os.path.join(store, key + ".json.gz")


def read(store: str, key: str) -> dict | None:
    """A kept result whose sources are as they were, or None."""
    try:
        with gzip.open(_path(store, key), "rt", encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError, EOFError):
        return None
    return doc if all(_sha(p) == sha for p, sha in doc["reads"]) else None


def _together(design, paths):
    """The layouts of ``paths`` as one, in the design's system."""
    import dataclasses
    from ..layout.text import load
    ents, insts, wires, nets, covers, whole = {}, {}, [], [], [], None
    for n, p in enumerate(paths):
        lay = load(p, design=design)
        whole = whole or lay
        names = {}
        for k, e in lay.entities.items():
            new = k
            old = ents.get(k)
            if old is not None and (old.name, lay.xy(old)) != (e.name, lay.xy(e)):
                owner, _, local = k.rpartition("/")     # a cover numbers its pieces file by file
                new = f"{owner}/{local}~{n}"
            names[k] = new
            ents[new] = e if new == k else dataclasses.replace(e, key=new)
        insts.update(lay.insts)
        nets += lay.nets
        covers += lay.covers
        for w in lay.wires:
            ends = []
            for end in (w.a, w.b):
                k, dot, connector = (end, "", "") if end in names else end.rpartition(".")
                ends.append(names.get(k, k) + dot + connector)
            wires.append(dataclasses.replace(w, a=ends[0], b=ends[1]))
    return dataclasses.replace(whole, entities=ents, insts=insts, wires=tuple(dict.fromkeys(wires)),
                               nets=tuple(dict.fromkeys(nets)),
                               covers=tuple(dict.fromkeys(covers)))


def run(words: dict) -> dict:
    """Do one job here: read the design again, stand its layouts in it, and say what fk knows."""
    from .. import force as forcemod
    from ..design.elaborate import elaborate
    from .block import analyse
    from .sources import fits
    forcemod.clear()
    if words["research"] is not None:
        r = words["research"]
        forcemod.force(research=r if isinstance(r, str) else tuple(r))
    doc = {"reads": [], "why": None, "differs": 0}
    try:
        more = {"module": words["module"]} if words["module"] else {}
        d = elaborate(words["source"], words["params"] or None, **more)
        doc["reads"] = [[p, sha] for p, sha in d.files]
        layout = _together(d, words["layouts"])
        ok, why, doc["differs"] = fits(d, layout)
        if not ok and not words["sure"]:
            doc["why"] = f"{os.path.basename(words['source'])} read with its defaults gives " \
                         f"another design: {why}"
            return doc
        doc.update(analyse(d, layout))
        doc["reads"] += [[p, _sha(p)] for p in doc.pop("lists")]
    except Exception as exc:                # one block's failure is that block's to say
        doc.update({"why": f"{type(exc).__name__}: {str(exc)[:600]}", "design": None})
        if not doc["reads"]:
            doc["reads"] = [[words["source"], _sha(words["source"])]]
    return doc


def _keep(store, key, doc):
    os.makedirs(store, exist_ok=True)
    from .tables import dumps
    path = _path(store, key)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=3, mtime=0) as f:
        f.write(dumps(doc))
    os.replace(tmp, path)


def main():
    """The worker: a job a line in, ``KEY SECONDS`` a line out."""
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)                           # whatever a step prints is no answer
    for line in sys.stdin:
        ask = json.loads(line)
        t = time.perf_counter()
        _keep(ask["store"], ask["key"], run(ask["words"]))
        out.write(f"{ask['key']} {time.perf_counter() - t:.2f}\n")
        out.flush()


class Pool:
    """Up to ``n`` worker processes. ``ask`` queues jobs, the first asked for first; ``done`` is
    called from a thread of the pool with a job's key and its seconds, None where its process
    ended without writing its file."""

    def __init__(self, store: str, n: int, done):
        self.store, self.n, self.done = store, max(1, n), done
        self.waiting, self.now = [], set()
        self._lock = threading.Condition()
        self._threads, self._procs, self._ended = [], [], False

    def ask(self, jobs, first=False):
        with self._lock:
            have = {j.key for j in self.waiting} | self.now
            new = [j for j in jobs if j.key not in have]
            self.waiting = new + self.waiting if first else self.waiting + new
            while len(self._threads) < min(self.n, len(self.waiting) + len(self.now)):
                t = threading.Thread(target=self._run, daemon=True)
                self._threads.append(t)
                t.start()
            self._lock.notify_all()

    def forget(self, keep):
        """Drop the waiting jobs whose key is not in ``keep``: what they were for has changed."""
        with self._lock:
            self.waiting = [j for j in self.waiting if j.key in keep]

    def front(self, key: str):
        with self._lock:
            mine = [j for j in self.waiting if j.key == key]
            self.waiting = mine + [j for j in self.waiting if j.key != key]

    def left(self) -> int:
        with self._lock:
            return len(self.waiting) + len(self.now)

    def close(self):
        with self._lock:
            self._ended, self.waiting = True, []
            self._lock.notify_all()
            for p in self._procs:
                p.kill()
        for t in self._threads:
            t.join(5)
        for p in self._procs:
            p.wait()
            for pipe in (p.stdin, p.stdout):
                try:
                    pipe.close()
                except OSError:             # words it had not read
                    pass

    def _start(self):
        flags = {}
        if os.name == "nt":                 # no window, and below the computer's other work
            flags["creationflags"] = 0x08000000 | 0x00004000
        here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        env["PYTHONPATH"] = os.pathsep.join(
            [here] + [p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p])
        with self._lock:
            if self._ended:                 # closed since the job was taken: nothing would end it
                raise OSError("the pool is closed")
            p = subprocess.Popen([sys.executable, "-m", "fk.atlas.work"], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                                 encoding="utf-8", **flags)
            self._procs.append(p)
        return p

    def _run(self):
        p = None
        while True:
            with self._lock:
                while not self.waiting and not self._ended:
                    self._lock.wait()
                if self._ended:
                    break
                job = self.waiting.pop(0)
                self.now.add(job.key)
            seconds = None
            try:
                if p is None or p.poll() is not None:
                    p = self._start()
                p.stdin.write(json.dumps({"store": self.store, "key": job.key,
                                          "words": job.words()}, default=str) + "\n")
                p.stdin.flush()
                answer = p.stdout.readline().split()
                seconds = float(answer[1]) if len(answer) == 2 else None
            except (OSError, ValueError):
                p = None
            with self._lock:
                self.now.discard(job.key)
            if not self._ended:
                self.done(job.key, seconds)


if __name__ == "__main__":
    main()

# TEST: V15 tests/test_atlas_base.py two files of one design are judged as one; a second run
#       judges nothing again; a changed source is judged again
