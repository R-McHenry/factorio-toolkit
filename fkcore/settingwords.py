"""fkcore.settingwords: the words a designer sets the router with (router 5.0; Rory 12-06: "flags
that the designer can use to decide them for themselves, as well as set weighting, and accepting
bottlenecks on any of them"; 12-08: settings under plain names, nothing climbs).

A ``routesettings.NetSettings`` holds one ``Choice`` (a mode, a weight, ``accept``) per setting.
This module is the text of those choices, the same in the three places one is written:

- the build script: ``route --settings "far off, ground weight 2, share off"`` (``--ladder`` is
  the older name for the same option, and still read), or without spaces:
  ``--settings far=off,ground=*2``;
- the ``.fk`` source: a ``settings`` line in a body (``settings: far off`` for the module or the
  file; ``settings fe, cu: share off`` for nets or module instances of that body; ``ladder`` is
  the older word for the same line), and on a net's own line ``accept SETTING ...``;
- a net's design file (``out\\design\\<factory>\\nets\\<net>.net``): a ``# ladder:`` line, kept by
  every build that rewrites the file.

Each later place is laid over the earlier one, setting by setting: the build's, then every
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
number; an inserter's name (``auto``, ``off``, or ``only``: no other type is laid); ``ground``
(``negotiate``, the default: a unit's nets negotiate as they are laid; ``off``: each net laid
once, in order); ``share`` (riding other nets' carriers: ``off`` turns it off). ``=`` reads as a
space, ``*N`` as ``weight N`` and ``+`` as a space, so a build script line needs no quotes.

Words the router's climb read, gone with it (12-08): ``lanes``, ``branch``, ``width``, ``tier``,
``effort`` and ``would``. A net's width and lane are its own line's ``width N`` and ``lane L|R``,
and belt tiers are the build's ``tier`` step (``--allow``). Written in a source or a build
script they are an error that says so; in a net file's ``# ladder:`` line (written by builds
before 12-08) they are passed over.

A setting is a tuple ``(name, mode, weight, accept)`` with None for a part not written. Pure,
stdlib only (``routesettings`` is imported where default settings are made).
"""
from __future__ import annotations

from dataclasses import replace

from .handopts import Choice

__all__ = ["SETTINGS", "HAND_SETTINGS", "RETIRED", "parse", "text", "laid", "diff", "of_flat",
           "resolve", "routing", "accepted", "own_base", "used", "relaid", "is_setting"]

#: the settings that are a ``Choice`` of ``NetSettings`` itself
SETTINGS = ("ground", "share")
#: the settings of ``NetSettings.hands`` (``handopts.Settings``); an inserter's name is one too
HAND_SETTINGS = ("far", "count")
#: words the climb read, taken out with it on 12-08 -> what to write instead
RETIRED = {
    "lanes": "a net's lane is its own line's `lane L` or `lane R`",
    "branch": "the router lays splitters as the route needs; there is no branch setting",
    "width": "a net's width is its own line's `width N`",
    "tier": "belt tiers are the build's `tier` step (`tier minimize --allow yellow,red`)",
    "effort": "nothing climbs: a route is laid under the settings as written",
    "would": "nothing climbs: a route is laid under the settings as written",
}
#: the words every setting's mode may be
_ANY = ("auto", "off")


def is_setting(word):
    """Whether ``word`` names a setting: one of ``SETTINGS`` or ``HAND_SETTINGS``, or an
    inserter."""
    return word in SETTINGS or word in HAND_SETTINGS or _is_hand(word)


def _is_hand(word):
    return isinstance(word, str) and word.endswith("inserter")


def _names():
    return ", ".join(HAND_SETTINGS + SETTINGS) + ", or an inserter's name"


def _number(tok, what):
    try:
        v = float(tok)
    except (TypeError, ValueError):
        raise ValueError(f"{what} needs a number, got {tok!r}") from None
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"{what} needs a number, got {tok!r}")
    return int(v) if v == int(v) else v


def _mode(name, tok):
    """``tok`` as setting ``name``'s mode, or a ValueError that says what the setting takes."""
    if tok in _ANY:
        return tok
    if name == "far":
        if tok == "last":
            return tok
        takes = "auto, off or last (a long hand only where no short one routes)"
    elif name == "count":
        try:
            n = _number(tok, "count")
        except ValueError:
            n = None
        if isinstance(n, int) and n >= 1:
            return n
        takes = "auto, off or a whole number of hands"
    elif name == "ground":
        if tok == "negotiate":
            return tok
        takes = ("negotiate (the default: the nets negotiate as they are laid) or off (each net "
                 "laid once, in order)")
    elif _is_hand(name):
        if tok == "only":
            return tok
        takes = "auto, off or only (no other inserter type is laid)"
    else:
        takes = "auto or off"
    raise ValueError(f"{name} {tok}: {name} takes {takes}")


def _weight(name, tok):
    w = _number(tok, f"{name} weight")
    if w <= 0:
        raise ValueError(f"{name} weight {tok}: a weight is above 0 (1 is the plain price)")
    return w


def _retired(word):
    return f"{word}: no such setting since the router stopped climbing (12-08): {RETIRED[word]}"


def parse(text_, lenient=False):
    """The settings ``text_`` writes: ((name, mode, weight, accept), ...) in the order written.
    A ValueError names what is wrong, in the designer's words. ``lenient``: a retired word
    (``RETIRED``) is passed over, not refused (a net file written before 12-08)."""
    out = []
    for raw in str(text_ or "").split(","):
        toks = raw.replace("=", " ").replace("*", " weight ").replace("+", " ").split()
        if not toks:
            continue
        head, rest = toks[0], toks[1:]
        if head == "accept":
            if not rest:
                raise ValueError(f"accept names a setting, like accept share (one of {_names()})")
            for r in rest:
                if r in RETIRED:
                    if lenient:
                        continue
                    raise ValueError(f"accept {_retired(r)}")
                if not is_setting(r):
                    raise ValueError(f"accept {r}: {r} is no setting (one of {_names()})")
                out.append((r, None, None, True))
            continue
        if head in RETIRED:
            if lenient:
                continue
            raise ValueError(_retired(head))
        if not is_setting(head):
            raise ValueError(f"{raw.strip()}: {head} is no setting (one of {_names()}, or accept)")
        if not rest:
            raise ValueError(f"{head}: say what of it, like {head} off, {head} weight 2 or "
                             f"{head} accept")
        mode = weight = accept = None
        k = 0
        while k < len(rest):
            tok = rest[k]
            if tok == "weight":
                if weight is not None or k + 1 >= len(rest):
                    raise ValueError(f"{raw.strip()}: weight is written once, with a number")
                weight = _weight(head, rest[k + 1])
                k += 2
                continue
            if tok == "accept":
                accept = True
            elif mode is None:
                mode = _mode(head, tok)
            else:
                raise ValueError(f"{raw.strip()}: {head} has one mode, got {mode} and {tok}")
            k += 1
        out.append((head, mode, weight, accept))
    return tuple(out)


def text(settings):
    """``settings`` as ``parse`` reads them: ``far off, ground weight 2, share accept``."""
    out = []
    for name, mode, weight, accept in settings or ():
        parts = [name]
        if mode is not None:
            parts.append(str(mode))
        if weight is not None:
            parts.append(f"weight {weight:g}")
        if accept:
            parts.append("accept")
        if len(parts) > 1:
            out.append(" ".join(parts))
    return ", ".join(out)


def _choice(old, mode, weight, accept):
    return Choice(old.mode if mode is None else mode,
                  old.weight if weight is None else float(weight),
                  old.accept if accept is None else bool(accept))


def _base():
    from .routesettings import NetSettings
    return NetSettings()


def laid(base, settings):
    """``base`` (a ``NetSettings``) with ``settings`` laid over it, one by one: a new one, the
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


def diff(s, base=None):
    """The settings that lay ``base`` (the defaults) into ``s``: what a net file records as the
    settings its route was laid under. () for the base itself."""
    base = base if base is not None else _base()
    out = []
    was = dict(_choices(base))
    for name, c in _choices(s):
        old = was.get(name, Choice())
        if c == old:
            continue
        out.append((name, None if c.mode == old.mode else c.mode,
                    None if c.weight == old.weight else c.weight,
                    None if c.accept == old.accept else c.accept))
    for name in was:
        if _is_hand(name) and name not in s.hands.types and was[name] != Choice():
            out.append((name, "auto", 1.0, False))
    # an accept taken back is not a word (accept is only ever set): written as the mode alone
    return tuple((r, m, w, a if a else None) for r, m, w, a in out
                 if not (m is None and w is None and not a))


def routing(s):
    """``s`` without its accepts: what the search lays by. Two with the same ``routing`` lay the
    same route; an ``accept`` only changes how a shortfall reads."""
    got = s
    for name, c in _choices(s):
        if c.accept:
            got = laid(got, ((name, None, None, False),))
    return got


def accepted(s):
    """The settings of ``s`` set to ``accept``, hands first."""
    return tuple(name for name, c in _choices(s) if c.accept)


def limits(s, base=None):
    """What ``s`` caps beyond the defaults, in words, for the judge (SPEC J3: a shortfall no
    stated bound proves reads limited by setting): every setting turned off, fixed or accepted.
    () at the defaults."""
    base = base if base is not None else _base()
    was = dict(_choices(base))
    out = []
    for name, c in _choices(s):
        if c.accept:
            out.append(f"accepted: {name}")
        elif c.mode != was.get(name, Choice()).mode and c.mode not in ("auto", "negotiate",
                                                                         "last"):
            out.append(f"{name} {c.mode}")
    return tuple(out)


# -- the settings of a design ---------------------------------------------------------------------
def of_flat(flat):
    """({body or instance path: settings}, {net: settings}) the source of ``flat`` writes: its
    ``settings`` lines (``Flat.ladders``, ``Flat.net_ladders``)."""
    modules = {k: tuple(v) for k, v in (getattr(flat, "ladders", None) or {}).items() if v}
    nets = {k: tuple(v) for k, v in (getattr(flat, "net_ladders", None) or {}).items() if v}
    return modules, nets


def own_base(flat, net, base=None):
    """The defaults a net file's ``used`` line is written against."""
    return base if base is not None else _base()


def used(flat, net, s):
    """The text of a net file's ``used`` line: what ``s`` (the settings ``net`` is routed
    under) sets beyond the defaults. "" when nothing."""
    return text(diff(s, own_base(flat, net)))


def relaid(flat, net, s, was):
    """Whether ``net``'s route, laid under the settings its file's ``used`` line records
    (``was``), is to be laid again under ``s``: the two differ in more than an accept
    (``routing``). A line that does not read counts as other settings."""
    try:
        then = laid(own_base(flat, net), parse(was, lenient=True))
    except ValueError:
        return True
    return routing(then) != routing(s)


def _inside(path, scope):
    return bool(scope) and path.startswith(scope + "/")


def resolve(flat=None, build=(), files=None, base=None):
    """{scope: NetSettings} for ``RouteCtx.net_settings``: every scope whose settings are not its
    parent's.

    ``build``: the build script's settings (``route --settings``); ``flat``: the design (its
    ``settings`` lines, ``of_flat``); ``files``: {net: settings} of the net files' ``# ladder:``
    lines. Laid in that order, the later over the earlier: the build's are scope ``""``, with the
    file body's own line over them; a module instance's are its parent's with its own line over
    them; a net's are those of the innermost instance it stands in with its words, then its
    file, over them. A pair (``a|b``, two nets on one belt) takes its left net's with the right
    net's own over them."""
    base = base if base is not None else _base()
    modules, nets = of_flat(flat) if flat is not None else ({}, {})
    files = {k: tuple(v) for k, v in (files or {}).items() if v}
    root = laid(laid(base, build), modules.get("", ()))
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
        mods[p] = laid(module_of(p, mods), modules[p])
    net_set = {}
    for name in sorted(set(nets) | set(files)):
        if "|" in name:
            continue
        net_set[name] = laid(laid(module_of(name, mods), nets.get(name, ())),
                             files.get(name, ()))
    for pair, (a, b) in sorted((getattr(flat, "pairs", None) or {}).items()):
        own = nets.get(b, ()) + files.get(b, ()) + files.get(pair, ())
        if a in net_set or own:
            net_set[pair] = laid(net_set.get(a) or module_of(a, mods), own)
    for name in sorted(files):
        if "|" in name and name not in net_set:
            net_set[name] = laid(module_of(name, mods), files[name])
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
