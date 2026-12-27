"""Layout <-> blueprint string, without change (L4, G19, G7, Y8, Y13).

A blueprint's tile (x, y) is cell (x, y) and its tile (0, 0) is the layout's origin (G19); every
position crosses through ``fk.geom.boundary`` (G7). The codec interprets no setting (Y8): an
entity's attributes are the game's blueprint fields as the game names them.

**Attributes and fields.** An attribute is text (``Entity.attrs``). Its value is the field's
JSON, written compactly with sorted keys (``{"comparator":"<"}``, ``5``, ``true``), or a plain
string when the field is a string (``iron-plate``); a string that would read as JSON (``5``,
``true``, ``"x"``) is written as its JSON string (``"5"``). The attribute is placed by its name:

- ``recipe`` is the entity's ``recipe``, with its quality as ``recipe_quality`` when the value
  carries one (``iron-gear-wheel@rare``);
- ``ug`` (``in`` or ``out``) is an underground belt's ``type`` (``input`` or ``output``);
- ``pick`` and ``drop`` (an inserter's vectors, ``fk.facts.arms``) are ``pickup_position`` and
  ``drop_position``;
- ``filter`` on an inserter (item names between bars) is ``filters`` with ``use_filters``: a
  whitelist of those items;
- ``control_behavior`` is the field's whole JSON object, and any other name the type's
  ``control_behavior`` has (``circuit_condition``, ``read_contents`` ...) is that field of it;
  reading gives each such field as its own attribute, and the fields the game has beyond its
  list as the rest of ``control_behavior``;
- every other name the type's blueprint entity has (``recipe``, ``bar``, ``filters``,
  ``request_filters``, ``items``, ``quality`` ...: ``fk/facts/data/blueprint_fields.json``) is
  that field;
- the toolkit's own attributes (``net``, ``own``, ``host``, ``power``, ``patch``, ``seed``) and
  any name the game has no field for ride in the entity's ``tags`` (``net`` as ``tags.net``, the
  rest as ``tags.fkp``), as does the entity's key (``tags.src``), so a blueprint read back gives
  every attribute back.

**Wires** (Y13). The layout's ``w`` rows are the blueprint's ``wires``: red 1 and green 2, a
combinator's output 3 and 4, copper 5 (6 for a power switch's right side). Poles pasted in one
blueprint get exactly the copper wires listed, so the codec lists the layout's and derives none.
The layout's record lines (header, ``inst``, ``net``, ``cover``, ``w``) ride in the blueprint's
``description``, so layout -> blueprint -> layout is the same text. A blueprint without them (the
game's own) has its wires read as ``w`` rows: a circuit wire's net is the ``owner`` argument (or
``bp``), a copper wire's is ``0``.

**Settings changed in place** (measured on 2.0.77): a paste over a standing entity sets its whole
state, and a control behaviour at the game's defaults is ignored, so an entity of ``RESET_TYPES``
whose layout row sets none is written with ``RESET_CB`` (off, with a condition that never holds)
unless ``reset=False``. Reading drops ``RESET_CB`` again.
"""
from __future__ import annotations

import difflib
import json
import os

from ..facts import quality as _quality
from ..facts import arms as _arms
from ..geom import Node, Piece, boundary
from .record import Layout, Entity, WireRec
from . import text as _text

__all__ = ["CodecError", "to_blueprint", "from_blueprint", "encode", "decode", "entity_json",
           "wire_list", "blueprint_fields", "unknown_field", "BLUEPRINT_VERSION", "RESET_TYPES",
           "RESET_CB", "TOOLKIT_ATTRS", "POLE_COPPER"]

#: the game's blueprint version marker (an opaque 2.0.77 format number)
BLUEPRINT_VERSION = 562949954076673
#: a blueprint renderer refuses a blueprint with no icon
BLUEPRINT_ICONS = [{"index": 1, "signal": {"type": "item", "name": "transport-belt"}}]
#: ``defines.wire_connector_id.pole_copper``
POLE_COPPER = 5
#: the attributes the toolkit keeps for itself (they ride in ``tags``)
TOOLKIT_ATTRS = ("net", "own", "host", "power", "patch", "seed")
#: the blueprint entity fields the codec writes from the layout row itself
_OWN = ("entity_number", "name", "position", "direction", "tags", "wires")
#: entity types whose paste writes a control behaviour whole when it differs from the defaults
RESET_TYPES = frozenset({"inserter", "transport-belt", "assembling-machine", "furnace", "pump",
                         "lamp", "power-switch", "train-stop", "agricultural-tower"})
#: the control behaviour of a ``RESET_TYPES`` entity whose layout row sets none
RESET_CB = {"circuit_enabled": False, "circuit_condition": {"comparator": "<", "constant": 1}}
_UG = {"in": "input", "out": "output"}
_UG_BACK = {v: k for k, v in _UG.items()}
#: connector ids by colour: (an entity's or a combinator's input, a combinator's output)
_CONNECTOR = {"red": (1, 3), "green": (2, 4)}


class CodecError(ValueError):
    """A layout or a blueprint the codec cannot carry."""


# -- the string ------------------------------------------------------------------------------------

def encode(obj: dict) -> str:
    """A blueprint's JSON -> the string the game imports (deterministic)."""
    import base64
    import zlib
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "0" + base64.b64encode(zlib.compress(text.encode("utf-8"), 9)).decode("ascii")


def decode(text: str) -> dict:
    """A blueprint string -> its JSON."""
    import base64
    import zlib
    if not isinstance(text, str) or not text.strip() or not text.strip()[0].isdigit():
        raise CodecError("a blueprint string starts with a version digit")
    body = text.strip()[1:]
    try:
        doc = json.loads(zlib.decompress(base64.b64decode(body + "=" * (-len(body) % 4)))
                         .decode("utf-8"))
    except Exception:
        raise CodecError("payload is not base64(zlib(JSON))") from None
    if not isinstance(doc, dict):
        raise CodecError("payload is not a JSON object")
    return doc


# -- the game's fields -----------------------------------------------------------------------------

_FIELDS = {}


def blueprint_fields() -> dict:
    """The blueprint fields each entity type takes (read from the game into
    ``fk/facts/data/blueprint_fields.json``); {} when the file is missing."""
    if "doc" not in _FIELDS:
        from ..facts import pack
        path = pack.path("blueprint_fields.json")
        try:
            with open(path, encoding="utf-8") as fh:
                _FIELDS["doc"] = json.load(fh)
        except (OSError, ValueError):
            _FIELDS["doc"] = {}
    return _FIELDS["doc"]


def _lists(kind):
    """(the type's blueprint entity fields, its control behaviour fields). A type the file does
    not have takes only the common fields; a type with no control behaviour has none."""
    doc = blueprint_fields()
    common = set(doc.get("common") or ())
    rec = (doc.get("types") or {}).get(kind)
    if rec is None:
        return common, set()
    return common | set(rec.get("bp") or ()), set(rec.get("cb") or ())


#: fields the game still takes and no longer writes (``blueprint_fields.json`` notes)
_LEGACY = {"roboport": ("read_logistics",)}
#: attributes a ``set`` may give that the toolkit reads or turns into fields itself, on any kind,
#: and on some kinds only (``fk.asks.nominal``)
_READ_ANY = ("control_behavior", "tags", "recipe_quality", "fuel") + TOOLKIT_ATTRS
_READ_KIND = {"inserter": ("filter", "pick", "drop"), "underground-belt": ("ug",),
              "offshore-pump": ("rate",), "mining-drill": ("rate", "yield", "resource")}


def unknown_field(catalog, name, field):
    """``(sentence, near fields)`` when a blueprint of entity ``name`` cannot carry ``field``
    (the game drops it without a word), else None; None too where the game's data does not know
    the entity."""
    doc = blueprint_fields()
    if not doc or not catalog.has_entity(name):
        return None
    kind = catalog.kind(name)
    bp, cb = _lists(kind)
    have = (bp | cb) - set(_OWN)
    if field in have or field in _LEGACY.get(kind, ()) or field in _READ_ANY \
            or field in _READ_KIND.get(kind, ()):
        return None
    near = _near(field, have)
    ver = doc.get("version") or "the game"
    return (f"{field}: a {name} has no such field in a blueprint ({ver}), so the game drops it; "
            + (f"near it: {', '.join(near)}" if near
               else f"its fields: {', '.join(sorted(have))}"), near)


def _near(field, have) -> list:
    """The fields of ``have`` that look like ``field``: by their words and their letters."""
    words = set(field.replace("-", "_").split("_"))

    def like(f):
        other = set(f.replace("-", "_").split("_"))
        return (len(words & other) / len(words | other)
                + difflib.SequenceMatcher(None, field, f).ratio())
    return [f for f in sorted(have, key=lambda f: (-like(f), f)) if like(f) >= 0.8][:3]


def _bad_constant(name):
    raise ValueError(name)


def _dec(text):
    """An attribute's text -> the field's value. Text that opens as an object and is no JSON is
    refused: the game reads no entity at all out of a blueprint with a field it cannot take."""
    try:
        return json.loads(text, parse_constant=_bad_constant)
    except ValueError:
        if isinstance(text, str) and text.lstrip().startswith("{"):
            raise CodecError(f"not JSON: {text[:120]}") from None
        return text


def _said(key, field, text):
    """``_dec`` of one entity's field; what it refuses names both."""
    try:
        return _dec(text)
    except CodecError as exc:
        raise CodecError(f"{key}: {field} is {exc}") from None


def _enc(value) -> str:
    """A field's value -> the attribute's text."""
    if isinstance(value, str):
        try:
            json.loads(value, parse_constant=_bad_constant)
        except ValueError:
            return value
        return json.dumps(value, ensure_ascii=False)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _is_reset(cb) -> bool:
    if not isinstance(cb, dict):
        return False
    got = {k: v for k, v in cb.items() if not (k == "circuit_enabled" and v is False)}
    return got == {"circuit_condition": RESET_CB["circuit_condition"]}


# -- positions (the game boundary, G7) -------------------------------------------------------------

def _facing(catalog, name, d):
    return None if catalog.size(name) == (1, 1) else d


def _to_game(catalog, name, cell, d):
    if catalog.is_rail(name):
        return float(cell[0]), float(cell[1])
    return boundary.to_game(cell, catalog.size(name), _facing(catalog, name, d))


def _from_game(catalog, name, x, y, d):
    if catalog.is_rail(name):
        if x != int(x) or y != int(y):
            raise ValueError(f"position ({x}, {y}) is not a {name}'s: a rail stands on whole "
                             "positions")
        return int(x), int(y)
    return boundary.from_game(x, y, catalog.size(name), _facing(catalog, name, d))


def _num(v):
    v = float(v)
    return int(v) if v == int(v) else v


# -- one entity ------------------------------------------------------------------------------------

def _hand_filter(value) -> dict:
    """The blueprint fields of an inserter's ``filter`` (item names between bars, at most five):
    the hand takes only these. The router writes it on a hand that would else pick up another
    net's item, and the judge reads it, so the game has to have it."""
    items = [x.strip() for x in str(value).replace(",", "|").split("|") if x.strip()]
    return {"use_filters": True, "filter_mode": "whitelist",
            "filters": [{"index": i, "name": n, "quality": "normal", "comparator": "="}
                        for i, n in enumerate(items, 1)]}


def entity_json(layout: Layout, catalog, e: Entity, number: int, *, reset: bool = True) -> dict:
    """One entity as the blueprint entity a paste places."""
    if not catalog.has_entity(e.name):
        raise CodecError(f"{e.key}: unknown entity {e.name}")
    d = layout.dir(e)
    try:
        x, y = _to_game(catalog, e.name, layout.xy(e), d)
    except ValueError as exc:
        raise CodecError(f"{e.key}: {exc}") from None
    out = {"entity_number": number, "name": e.name, "position": {"x": float(x), "y": float(y)}}
    if d is not None:
        out["direction"] = int(d)
    kind = catalog.kind(e.name)
    bp_fields, cb_fields = _lists(kind)
    attrs = dict(e.attrs)
    tags = {"src": e.key}
    fkp = {}
    cb = {}
    recipe = attrs.pop("recipe", None)
    if recipe:
        out["recipe"], rq = _quality.split(recipe)
        if rq != _quality.NORMAL:
            out["recipe_quality"] = rq
    ug = attrs.pop("ug", None)
    if ug is not None:
        if ug not in _UG:
            raise CodecError(f"{e.key}: ug is in or out, got {ug!r}")
        out["type"] = _UG[ug]
    arm = {k: attrs.pop(k) for k in ("pick", "drop") if k in attrs}
    if arm:
        out.update(_arms.blueprint_fields(dict(arm)))
        fkp.update(arm)
    if kind == "inserter" and attrs.get("filter"):
        fkp["filter"] = attrs.pop("filter")
        out.update(_hand_filter(fkp["filter"]))
    base_cb = attrs.pop("control_behavior", None)
    extra_tags = attrs.pop("tags", None)
    for k, v in attrs.items():
        if k in TOOLKIT_ATTRS:
            if k == "net":
                tags["net"] = v
            else:
                fkp[k] = v
        elif k in _OWN:
            raise CodecError(f"{e.key}: {k} is written from the layout row, not set")
        elif k in cb_fields and k not in bp_fields:
            cb[k] = _said(e.key, k, v)
        elif k in bp_fields or k == "recipe_quality":
            out[k] = _said(e.key, k, v)
        else:
            fkp[k] = v
    if base_cb is not None:
        got = _dec(base_cb)
        if not isinstance(got, dict):
            raise CodecError(f"{e.key}: control_behavior is a JSON object, got {base_cb!r}")
        cb = dict(got, **cb)
    if cb:
        out["control_behavior"] = cb
    elif reset and kind in RESET_TYPES:
        out["control_behavior"] = json.loads(json.dumps(RESET_CB))
    if extra_tags is not None:
        got = _dec(extra_tags)
        if not isinstance(got, dict) or {"src", "net", "fkp"} & set(got):
            raise CodecError(f"{e.key}: tags is a JSON object without src, net or fkp")
        tags.update(got)
    if fkp:
        tags["fkp"] = fkp
    out["tags"] = tags
    return out


def _entity_attrs(entity: dict, name: str, kind: str, catalog) -> tuple:
    """A blueprint entity -> its attributes (the inverse of what :func:`entity_json` places)."""
    extra = {f: v for f, v in entity.items() if f not in _OWN}
    tags = dict(entity.get("tags") or {})
    attrs = {}
    if extra.get("recipe"):
        attrs["recipe"] = _quality.key(extra.pop("recipe"), extra.pop("recipe_quality", None))
    else:
        extra.pop("recipe", None)
        extra.pop("recipe_quality", None)
    if kind == "underground-belt" and extra.get("type") in _UG_BACK:
        attrs["ug"] = _UG_BACK[extra.pop("type")]
    fkp = dict(tags.pop("fkp", None) or {})
    src, net = tags.pop("src", None), tags.pop("net", None)
    if net is not None:
        attrs["net"] = net
    # an inserter's vectors that came from ``pick`` / ``drop``
    arm = {k: fkp[k] for k in ("pick", "drop") if k in fkp}
    if arm:
        made = _arms.blueprint_fields(dict(arm))
        for f, v in made.items():
            if extra.get(f) == v:
                del extra[f]
    # and the fields that came from its ``filter``
    if kind == "inserter" and fkp.get("filter"):
        for f, v in _hand_filter(fkp["filter"]).items():
            if extra.get(f) == v:
                del extra[f]
    _bp, cb_fields = _lists(kind)
    cb = extra.pop("control_behavior", None)
    if cb is not None and is_reset_cb(cb):
        cb = None
    if isinstance(cb, dict):
        cb = dict(cb)
        for k in [k for k in cb if k in cb_fields]:
            attrs[k] = _enc(cb.pop(k))
        if cb:
            attrs["control_behavior"] = _enc(cb)
    elif cb is not None:
        attrs["control_behavior"] = _enc(cb)
    for f, v in extra.items():
        attrs[f] = _enc(v)
    attrs.update({k: str(v) for k, v in fkp.items()})
    if tags:
        attrs["tags"] = _enc(tags)
    return src, tuple(sorted(attrs.items()))


def is_reset_cb(cb) -> bool:
    """True for ``RESET_CB`` as the codec writes it or as the game exports it."""
    return _is_reset(cb)


# -- wires -----------------------------------------------------------------------------------------

def _connector(colour, port=None) -> int:
    if colour == "copper":
        return 6 if port == "right" else POLE_COPPER
    return _CONNECTOR[colour][1 if port == "out" else 0]


def _links(index, wires) -> list:
    """[(i, ci, j, cj)] for the ``w`` rows whose two ends are in ``index`` ({key: row}), the
    lower end first, sorted, each once."""
    out = set()
    for w in wires:
        (ka, pa), (kb, pb) = _text.split_end(w.a), _text.split_end(w.b)
        if ka in index and kb in index:
            a = (index[ka], _connector(w.colour, pa))
            b = (index[kb], _connector(w.colour, pb))
            out.add(min(a, b) + max(a, b))
    return sorted(out)


def wire_list(order, wires) -> list:
    """The blueprint's ``wires``: [[i, ci, j, cj]] with 1-based entity numbers, for the ``w``
    rows ``wires`` whose ends are among the keys ``order`` (in entity-number order)."""
    index = {k: i for i, k in enumerate(order)}
    return [[i + 1, ci, j + 1, cj] for i, ci, j, cj in _links(index, wires)]


def _wire_row(net, a, ca, b, cb, kinds):
    """A blueprint wire -> a ``w`` row."""
    colour = {1: "red", 2: "green", 3: "red", 4: "green", 5: "copper", 6: "copper"}.get(ca)
    if colour is None or ca not in (1, 2, 3, 4, 5, 6) or cb not in (1, 2, 3, 4, 5, 6):
        return None

    def end(key, c):
        if c in (3, 4):
            return f"{key}.out"
        if c == 6:
            return f"{key}.right"
        if c == 5 and kinds.get(key) == "power-switch":
            return f"{key}.left"
        return key
    return WireRec(net if colour != "copper" else "0", colour, end(a, ca), end(b, cb))


# -- layout <-> blueprint --------------------------------------------------------------------------

def to_blueprint(layout, catalog, *, keys=None, reset: bool = True) -> dict:
    """A layout (or the entities ``keys`` names) -> a blueprint's JSON, ``{"blueprint": {...}}``.
    ``entity_number`` follows natural key order. Deterministic."""
    wanted = layout.entities if keys is None else {k: layout.entities[k] for k in keys
                                                   if k in layout.entities}
    order = sorted(wanted, key=_text.natural_key)
    entities = [entity_json(layout, catalog, wanted[k], i + 1, reset=reset)
                for i, k in enumerate(order)]
    kept = [w for w in layout.wires
            if _text.split_end(w.a)[0] in wanted and _text.split_end(w.b)[0] in wanted]
    sub = layout._replace(entities=dict(wanted), wires=tuple(kept))
    bp = {"item": "blueprint", "entities": entities, "version": BLUEPRINT_VERSION,
          "icons": BLUEPRINT_ICONS, "description": "\n".join(_text.record_lines(sub))}
    links = wire_list(order, kept)
    if links:
        bp["wires"] = links
    if layout.name:
        bp["label"] = layout.name
    return {"blueprint": bp}


def from_blueprint(bp, catalog, node=None, owner: str = ""):
    """A blueprint's JSON (or string) -> a ``Layout`` whose keys are ``<owner>/<n>``, ``n`` the
    entity's number, where the blueprint carries no key of its own (``tags.src``). The layout's
    own records ride in the description; wires the blueprint lists beyond them become ``w``
    rows."""
    if isinstance(bp, str):
        bp = decode(bp)
    if not isinstance(bp, dict):
        raise CodecError("not a blueprint")
    section = bp.get("blueprint", bp)
    if not isinstance(section, dict):
        raise CodecError("payload has no blueprint object")
    listed = section.get("entities") or []
    if not isinstance(listed, list):
        raise CodecError("blueprint entities is not a list")
    ordered = sorted(((i, e) for i, e in enumerate(listed) if isinstance(e, dict)),
                     key=lambda p: (p[1].get("entity_number", p[0]), p[0]))
    desc = section.get("description") or ""
    base = None
    if desc.startswith("fkp 3"):
        try:
            base = _text.loads(desc, path="<blueprint description>")
        except _text.FkpError as exc:
            raise CodecError(f"the description is no layout: {exc}") from None
    name = base.name if base is not None else (section.get("label") or "")
    node = node or (base.node if base is not None else Node(name or "layout"))
    ents, number, kinds = {}, {}, {}
    for _i, entity in ordered:
        ename = entity.get("name")
        if not isinstance(ename, str) or not catalog.has_entity(ename):
            raise CodecError(f"unknown entity {ename!r}")
        pos = entity.get("position") or {}
        d = entity.get("direction")
        try:
            cell = _from_game(catalog, ename, _num(pos.get("x", 0.0)), _num(pos.get("y", 0.0)), d)
        except ValueError as exc:
            raise CodecError(f"{ename}: {exc}") from None
        src, attrs = _entity_attrs(entity, ename, catalog.kind(ename), catalog)
        n = entity.get("entity_number", _i + 1)
        key = src or f"{owner or 'bp'}/{n}"
        if key in ents:
            raise CodecError(f"duplicate key {key}")
        ents[key] = Entity(key, ename, Piece(cell[0], cell[1], d, node), attrs)
        number[n] = key
        kinds[key] = catalog.kind(ename)
    wires = list(base.wires) if base is not None else []
    index = {k: i for i, k in enumerate(ents)}
    explained = set(_links(index, wires))
    extra = set()
    for w in section.get("wires") or []:
        if not (isinstance(w, list) and len(w) == 4 and all(isinstance(v, int) for v in w)):
            continue
        a, ca, b, cb = w
        if a not in number or b not in number:
            continue
        ka, kb = number[a], number[b]
        link = (index[ka], ca, index[kb], cb)
        link = min(link, (link[2], link[3], link[0], link[1]))
        if link in explained or link in extra:
            continue
        row = _wire_row(owner or "bp", ka, ca, kb, cb, kinds)
        if row is not None:
            extra.add(link)
            wires.append(row)
    if base is not None:
        return Layout(name=name, node=node, entities=ents, insts=dict(base.insts),
                      nets=base.nets, covers=base.covers, wires=_text.sort_wires(wires),
                      area=base.area)
    return Layout(name=name, node=node, entities=ents, wires=_text.sort_wires(wires))


# TEST: L4 layout -> blueprint -> layout is the same layout, for every entity type and field
# TEST: G19 a blueprint's tile (x, y) is cell (x, y) and tile (0, 0) is the layout's origin
# TEST: Y13 poles pasted in one blueprint get exactly the copper wires the layout lists
# TEST: Y8 a field set on an entity is written as the game's blueprint has it, nothing interpreted
