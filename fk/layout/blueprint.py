"""Layout <-> blueprint string, without change (L4, G19, G7, Y8, Y13).

A blueprint's tile (x, y) is cell (x, y) and its tile (0, 0) is the layout's origin (G19); every
position crosses through ``fk.geom.boundary`` (G7). Entity attributes are the game's blueprint
fields as the game names them (``fk/facts/data/blueprint_fields.json``); the codec interprets
none of them (Y8). The layout's ``w`` lines become the blueprint's wires, copper wires included,
so poles pasted in one blueprint get exactly the copper wires the layout lists (Y13).
"""
from __future__ import annotations

__all__ = ["CodecError", "to_blueprint", "from_blueprint", "encode", "decode"]


class CodecError(ValueError):
    pass


def encode(obj: dict) -> str:
    """A blueprint's JSON -> the string the game imports."""
    import base64
    import json
    import zlib
    return "0" + base64.b64encode(zlib.compress(json.dumps(obj, separators=(",", ":")).encode(), 9)).decode()


def decode(text: str) -> dict:
    """A blueprint string -> its JSON."""
    import base64
    import json
    import zlib
    return json.loads(zlib.decompress(base64.b64decode(text.strip()[1:])))


def to_blueprint(layout, catalog, *, keys=None) -> dict:
    """A layout (or the entities ``keys`` names) -> a blueprint's JSON."""
    # STUB: the prototype's codec.blueprint / entity_json / wire_list
    # TEST: L4 layout -> blueprint -> layout is the same layout, for every entity type and field
    raise NotImplementedError


def from_blueprint(bp: dict, catalog, node=None, owner: str = ""):
    """A blueprint's JSON -> a ``Layout`` whose keys are ``<owner>/<n>``."""
    # STUB: the prototype's codec.read_blueprint / parse_blueprint
    raise NotImplementedError
