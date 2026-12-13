"""``Literal<file=...>``: a blueprint or an entity list brought into a design whole (M27, G19).

The file is a blueprint string or an entity list (``fk.layout.text`` entity lines, each with a
name the module can refer to). Its entities are placed about the Literal's origin: blueprint
tile (0, 0) is the Literal's cell (0, 0) (G19), through the game boundary's conversion (G7).
They are the player's (S3). A Literal has no ports and is never a connection.

A Literal's other parameters are put into the file's text where it writes ``$name``, before it
is read, so one entity list serves a family of machines (``Literal<file="machine.ent",
entity=$entity, recipe=$recipe>``). See NOTES.md.
"""
from __future__ import annotations

__all__ = ["read", "names_of", "machine_of"]


def read(path: str, params: dict, node, catalog):
    """A Literal file -> (entity rows in ``node``, {name: entity index}, findings)."""
    # STUB: blueprint string -> fk.layout.blueprint.read; entity list -> fk.layout.text entity
    # lines; substitute $name first
    # TEST: M27 a Literal has no ports and is never a connection
    # TEST: G19 blueprint tile (x, y) is cell (x, y); the origin is the blueprint's tile (0, 0)
    # TEST: X9 a reading written as a Literal file reads back without change
    raise NotImplementedError


def names_of(rows) -> dict:
    """The names a module may use for a Literal's entities (``set``, wire ends, wire and power
    ports): the name each entity line gives, or the prototype name where it is the only one."""
    # STUB
    raise NotImplementedError


def machine_of(rows, cells, catalog):
    """The machine a port stands on (M20): the one entity of the Literal whose footprint holds
    the port's cells or the cell behind the port's edge, with its recipe, modules and what its
    recipe takes and makes. None when the port stands on no machine."""
    # STUB
    raise NotImplementedError
