"""fkcore.settingwords: the words a designer sets the router with (router 5.0; Rory 12-06: "flags
that the designer can use to decide them for themselves, as well as set weighting, and accepting
bottlenecks on any of them"; 12-08: settings under plain names, nothing climbs).

A ``routesettings.NetSettings`` holds one ``Choice`` (a mode, a weight, ``accept``) per setting.
This module is the text of those choices, the same in the three places one is written:

- the make script: ``route --settings "far off, ground weight 2, share off"`` (``--ladder`` is
  the older name for the same option, and still read), or without spaces:
  ``--settings far=off,ground=*2``;
- the ``.fk`` source: a ``settings`` line in a body (``settings: far off`` for the module or the
  file; ``settings fe, cu: share off`` for nets or module instances of that body; ``ladder`` is
  the older word for the same line), and on a net's own line ``accept SETTING ...``;
- a net's design file (``out\\design\\<factory>\\nets\\<net>.net``): a ``# ladder:`` line, kept by
  every compile that rewrites the file.

Each later place is placed over the earlier one, setting by setting: the compile's, then every
module the net stands in from the outside in, then the net's own words, then its file.
``resolve`` makes the ``{scope: NetSettings}`` that ``RouteCtx.settings_of`` reads.

The grammar, one setting per comma::

    settings := setting (',' setting)*
    setting  := NAME part+ | 'accept' NAME+
    part     := MODE | 'weight' N | 'accept'
    NAME     := far | count | ground | share | <an inserter>
    MODE     := auto | off | <the setting's own fixed value>

``far``: the far row of long-handed inserters (``auto``, ``off``, or ``last``: a long hand only
where no short one routes, the default); ``count``: the number of hands at an end, a whole
number; an inserter's name (``auto``, ``off``, or ``only``: no other type is placed); ``ground``
(``negotiate``, the default: a unit's nets negotiate as they are placed; ``off``: each net placed
once, in order); ``share`` (riding other nets' carriers: ``off`` turns it off). ``=`` reads as a
space, ``*N`` as ``weight N`` and ``+`` as a space, so a make script line needs no quotes.

Words the router's climb read, gone with it (12-08): ``lanes``, ``branch``, ``width``, ``tier``,
``effort`` and ``would``. A net's width and lane are its own line's ``width N`` and ``lane L|R``,
and belt tiers are the compile's ``tier`` step (``--allow``). Written in a source or a make
script they are an error that says so; in a net file's ``# ladder:`` line (written by compiles
before 12-08) they are passed over.

A setting is a tuple ``(name, mode, weight, accept)`` with None for a part not written. Pure,
stdlib only (``routesettings`` is imported where default settings are made).
"""
from __future__ import annotations

from dataclasses import replace

from .handopts import Choice

__all__ = ["SETTINGS", "HAND_SETTINGS", "RETIRED", "placed", "of_flat", "resolve", "routing"]

#: the settings that are a ``Choice`` of ``NetSettings`` itself
SETTINGS = ("ground", "share")
#: the settings of ``NetSettings.hands`` (``handopts.Settings``); an inserter's name is one too
HAND_SETTINGS = ("far", "count")
#: words the climb read, taken out with it on 12-08 -> what to write instead
RETIRED = {
    "lanes": "a net's lane is its own line's `lane L` or `lane R`",
    "branch": "the router places splitters as the route needs; there is no branch setting",
    "width": "a net's width is its own line's `width N`",
    "tier": "belt tiers are the compile's `tier` step (`tier minimize --allow yellow,red`)",
    "effort": "a route is placed under the settings as written",
    "would": "a route is placed under the settings as written",
}
#: the words every setting's mode may be
_ANY = ("auto", "off")


def _is_hand(word):
    return isinstance(word, str) and word.endswith("inserter")


def _choice(old, mode, weight, accept):
    return Choice(old.mode if mode is None else mode,
                  old.weight if weight is None else float(weight),
                  old.accept if accept is None else bool(accept))


def _base():
    from .routesettings import NetSettings
    return NetSettings()


def placed(base, settings):
    """``base`` (a ``NetSettings``) with ``settings`` placed over it, one by one: a new one, the
    given one untouched. A part a setting does not write keeps the base's."""
    got = base
    for name, mode, weight, accept in settings or ():
        if name in SETTINGS:
            got = replace(got, **{name: _choice(getattr(got, name), mode, weight, accept)})
        elif name in HAND_SETTINGS:
            got = replace(got, hands=replace(got.hands, **{
                name: _choice(getattr(got.hands, name), mode, weight, accept)}))
        elif _is_hand(name):
            types = dict(got.hands.types)
            types[name] = _choice(got.hands.type_choice(name), mode, weight, accept)
            got = replace(got, hands=replace(got.hands, types=types))
        else:
            raise ValueError(f"{name} is no setting")
    return got


def _choices(s):
    """[(name, Choice)] of every choice ``s`` holds, the hands first."""
    out = [(r, getattr(s.hands, r)) for r in HAND_SETTINGS]
    out += [(n, c) for n, c in sorted(s.hands.types.items())]
    return out + [(r, getattr(s, r)) for r in SETTINGS]


def routing(s):
    """``s`` without its accepts: what the search places by. Two with the same ``routing`` place the
    same route; an ``accept`` only changes how a shortfall reads."""
    got = s
    for name, c in _choices(s):
        if c.accept:
            got = placed(got, ((name, None, None, False),))
    return got


# -- the settings of a design ---------------------------------------------------------------------
def of_flat(flat):
    """({body or instance path: settings}, {net: settings}) the source of ``flat`` writes: its
    ``settings`` lines (``Flat.ladders``, ``Flat.net_ladders``)."""
    modules = {k: tuple(v) for k, v in (getattr(flat, "ladders", None) or {}).items() if v}
    nets = {k: tuple(v) for k, v in (getattr(flat, "net_ladders", None) or {}).items() if v}
    return modules, nets


def _inside(path, scope):
    return bool(scope) and path.startswith(scope + "/")


def resolve(flat=None, compile=(), files=None, base=None):
    """{scope: NetSettings} for ``RouteCtx.net_settings``: every scope whose settings are not its
    parent's.

    ``compile``: the make script's settings (``route --settings``); ``flat``: the design (its
    ``settings`` lines, ``of_flat``); ``files``: {net: settings} of the net files' ``# ladder:``
    lines. Placed in that order, the later over the earlier: the compile's are scope ``""``, with the
    file body's own line over them; a module instance's are its parent's with its own line over
    them; a net's are those of the innermost instance it stands in with its words, then its
    file, over them. A pair (``a|b``, two nets on one belt) takes its left net's with the right
    net's own over them."""
    base = base if base is not None else _base()
    modules, nets = of_flat(flat) if flat is not None else ({}, {})
    files = {k: tuple(v) for k, v in (files or {}).items() if v}
    root = placed(placed(base, compile), modules.get("", ()))
    out = {"": root}
    paths = sorted((p for p in modules if p), key=lambda p: (p.count("/"), p))

    def module_of(name, mods):
        best = ""
        for p in mods:
            if p and len(p) > len(best) and _inside(name, p):
                best = p
        return mods[best] if best else root
    mods = {}
    for p in paths:
        mods[p] = placed(module_of(p, mods), modules[p])
    net_set = {}
    for name in sorted(set(nets) | set(files)):
        if "|" in name:
            continue
        net_set[name] = placed(placed(module_of(name, mods), nets.get(name, ())),
                             files.get(name, ()))
    for pair, (a, b) in sorted((getattr(flat, "pairs", None) or {}).items()):
        own = nets.get(b, ()) + files.get(b, ()) + files.get(pair, ())
        if a in net_set or own:
            net_set[pair] = placed(net_set.get(a) or module_of(a, mods), own)
    for name in sorted(files):
        if "|" in name and name not in net_set:
            net_set[name] = placed(module_of(name, mods), files[name])
    for p, got in mods.items():
        if got != module_of(p, {q: m for q, m in mods.items() if q != p}):
            out[p] = got
    for name, got in net_set.items():
        if name in mods or got != module_of(name, mods):
            out[name] = got
    # one name, two meanings (a net named as a module instance is): the name is the net's, and
    # every net inside the instance gets an entry of its own, so none reads the net's settings
    # as its module's (``settings_of`` takes the longest scope that is a prefix)
    names = getattr(flat, "nets", {}) if flat is not None else {}
    for name in [n for n in net_set if n in out]:
        for m in names:
            if _inside(m, name) and m not in out:
                out[m] = module_of(m, mods)
    return out
