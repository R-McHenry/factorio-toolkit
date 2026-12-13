"""The viewer: a private game that draws layouts (V2).

It shows no window and talks to no account or outside service. It holds only the layout being
drawn; it never reads or writes a real game, and nothing in it is kept except the image.

- ``viewer``  start the client, send one picture's Lua, take the screenshot, clear
- ``server``  the viewer kept running between pictures, on a local port
- ``pdb``     the game's symbols, for the calls the viewer makes into the client
- ``lua/``    ground, build, paint, state, clear

The client runs under Frida (the ``frida`` package; Pillow joins a picture drawn in tiles).
Neither is needed to import ``fk``: ``fk.picture`` says as data when the viewer cannot start (V8).
"""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def source_files():
    """The viewer's own files: its Python, its agent and its Lua."""
    return sorted([*HERE.glob("*.py"), *HERE.glob("*.js"), *HERE.glob("lua/*.lua")])


def source_fingerprint():
    """The viewer's code as one hash: a running viewer with another is stale."""
    h = hashlib.sha256()
    for p in source_files():
        h.update(p.name.encode())
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]

# TEST: V2 after a picture the viewer's surface holds nothing of the layout
