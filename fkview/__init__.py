"""fkview: the viewer, a private Factorio client that draws layouts (SPEC section 14).

``fkview.viewer`` drives the client (Frida, the game's own screenshot renderer);
``fkview.server`` keeps it running between pictures. ``fkcore.picture`` is the toolkit's
call and starts the server when needed. ``fkview.pdb``, ``fkview.xref`` and ``fkview.disasm``
read the game's ``factorio.pdb`` and code: how the viewer's calls were found. Needs the
``frida`` package (and Pillow when a picture is drawn in pieces); fkcore does not.
"""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def source_files():
    return sorted([*HERE.glob("*.py"), *HERE.glob("*.js"), *HERE.glob("lua/*.lua")])


def source_fingerprint():
    """The viewer's code as one hash: a running viewer with another is stale."""
    h = hashlib.sha256()
    for p in source_files():
        h.update(p.name.encode())
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]
