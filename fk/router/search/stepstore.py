# carried: partial, from prototype/fkcore/stepstore.py
"""The part of fkcore.stepstore the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

import hashlib
import os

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


