"""fkcore.rungs: the words a designer sets a ladder with (router 5.0, PLAN-ROUTER step 5: "flags
that the designer can use to decide them for themselves, as well as set weighting, and accepting
bottlenecks on any of them").

A ``ladder.Ladder`` holds one ``Choice`` (a mode, a weight, ``accept``) per rung. This module is
the text of those choices, the same in the three places one is written:

- the build script: ``route --ladder "far off, ground weight 2, accept tier, effort 5"``
  (or without spaces: ``--ladder far=off,ground=*2,tier=accept,effort=5``);
- the ``.fk`` source: a ``ladder`` line in a body (``ladder: far off`` for the module or the
  file; ``ladder fe, cu: width auto`` for nets or module instances of that body), and on a net's
  own line the words ``width N | auto | off``, ``lane L | R`` and ``accept RUNG ...``;
- a net's design file (``out\\design\\<factory>\\nets\\<net>.net``): a ``# ladder:`` line, kept
  by every build that rewrites the file.

Each later place is laid over the earlier one, rung by rung: the build's, then every module the
net stands in from the outside in, then the net's own words, then its file. ``resolve`` makes
the ``{scope: Ladder}`` that ``ladder.RouteCtx.ladder_of`` reads.

The grammar, one setting per comma::

    settings := setting (',' setting)*
    setting  := RUNG part+ | 'accept' RUNG+ | 'effort' N | 'would'
    part     := MODE | 'weight' N | 'accept'
    RUNG     := far | count | lanes | branch | ground | width | tier | share | <an inserter>
    MODE     := auto | off | <the rung's own fixed value>

The rungs, cheapest first, as PLAN-ROUTER numbers them: 1 the hands (``far``: the far row of
long-handed inserters, also ``last``; ``count``: the number of hands at an end, a whole number;
an inserter's name, ``only`` to lay no other type); 2 ``lanes`` (``L`` or ``R``: the ``lane``
word); 3 ``branch``; 4 ``ground``; 5 ``width`` (a number of lanes as the ``width`` word counts
them: 2 both lanes of one belt, 4 two belts); 6 ``tier`` (the fastest allowed: a belt's name,
or ``yellow``, ``red``, ``blue``, ``turbo`` as the tiers step and the ladder's lines name them);
and ``share`` (riding
other nets' carriers).

Rung 1 is the only rung the climb takes by default (Rory 12-07, "concessions to finish sooner"):
``lanes``, ``branch``, ``width`` and ``tier`` are ``off`` until a setting turns them on
(``auto`` or a fixed value: ``width auto``, ``lanes auto``, ``tier red``); ``ground`` is
``negotiate`` (the nets negotiate as they are laid; ``ground auto`` lets the climb negotiate
them again, ``ground off`` lays each net once, in order). ``would``: a row stopped by an off rung
says what that rung would buy (it is laid, judged and undone, as costly as a climb), on request
only. ``=`` reads as a space, ``*N`` as ``weight N`` and ``+`` as a space, so a
build script line needs no quotes.

A setting is a tuple ``(rung, mode, weight, accept)`` with None for a part not written;
``("effort", N, None, None)`` is the climbs a unit gets, ``("would", True, None, None)`` the
request for what an off rung would buy. Pure, stdlib only (``ladder`` is
imported where a default ``Ladder`` is made).
"""
from __future__ import annotations

from dataclasses import replace

from .handopts import Choice

__all__ = ["RUNGS", "HAND_RUNGS", "parse", "text", "laid", "diff", "of_flat", "resolve",
           "routing", "accepted", "own_base", "used", "relaid"]

#: the rungs that are a ``Choice`` of the ``Ladder`` itself
RUNGS = ("lanes", "branch", "ground", "width", "tier", "share")
#: the tier rung's words beside a belt's name (``fkcore.tiers.TIERS``)
TIER_WORDS = ("yellow", "red", "blue", "turbo")
#: the rungs of the ladder's ``hands`` (``handopts.Settings``); an inserter's name is one too
HAND_RUNGS = ("far", "count")
#: the words every rung's mode may be
_ANY = ("auto", "off")


def is_rung(word):
    """Whether ``word`` names a rung: one of ``RUNGS`` or ``HAND_RUNGS``, or an inserter."""
    return word in RUNGS or word in HAND_RUNGS or _is_hand(word)


def _is_hand(word):
    return isinstance(word, str) and word.endswith("inserter")


def _number(tok, what):
    try:
        v = float(tok)
    except (TypeError, ValueError):
        raise ValueError(f"{what} needs a number, got {tok!r}") from None
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"{what} needs a number, got {tok!r}")
    return int(v) if v == int(v) else v


def _mode(rung, tok):
    """``tok`` as rung ``rung``'s mode, or a ValueError that says what the rung takes."""
    if tok in _ANY:
        return tok
    if rung == "far":
        if tok == "last":
            return tok
        takes = "auto, off or last (a long hand only where no short one routes)"
    elif rung == "count":
        try:
            n = _number(tok, "count")
        except ValueError:
            n = None
        if isinstance(n, int) and n >= 1:
            return n
        takes = "auto, off or a whole number of hands"
    elif rung == "lanes":
        if tok in ("L", "R"):
            return tok
        takes = "auto, off, L or R"
    elif rung == "width":
        try:
            n = _number(tok, "width")
        except ValueError:
            n = None
        if isinstance(n, int) and (n in (1, 2) or n > 2 and n % 2 == 0):
            return n
        takes = ("auto, off or a number of lanes (1, 2 for both lanes of a belt, or an even "
                 "number: 4 is two belts)")
    elif rung == "tier":
        if isinstance(tok, str) and (tok in TIER_WORDS
                                     or tok.endswith("belt") and not tok[:1].isdigit()):
            return tok
        takes = "auto, off, yellow, red, blue, turbo or a belt's name (fast-transport-belt)"
    elif rung == "ground":
        if tok == "negotiate":
            return tok
        takes = ("auto (the climb negotiates again), off (no negotiation) or negotiate (the "
                 "default: the nets negotiate as they are laid)")
    elif _is_hand(rung):
        if tok == "only":
            return tok
        takes = "auto, off or only (no other inserter type is laid)"
    else:
        takes = "auto or off"
    raise ValueError(f"{rung} {tok}: {rung} takes {takes}")


def _weight(rung, tok):
    w = _number(tok, f"{rung} weight")
    if w <= 0:
        raise ValueError(f"{rung} weight {tok}: a weight is above 0 (1 is the plain price)")
    return w


def parse(text_):
    """The settings ``text_`` writes: ((rung, mode, weight, accept), ...) in the order written.
    A ValueError names what is wrong, in the designer's words."""
    out = []
    for raw in str(text_ or "").split(","):
        toks = raw.replace("=", " ").replace("*", " weight ").replace("+", " ").split()
        if not toks:
            continue
        head, rest = toks[0], toks[1:]
        if head == "accept":
            if not rest:
                raise ValueError("accept names a rung, like accept tier (one of "
                                 f"{', '.join(HAND_RUNGS + RUNGS)}, or an inserter's name)")
            for r in rest:
                if not is_rung(r):
                    raise ValueError(f"accept {r}: {r} is no rung (one of "
                                     f"{', '.join(HAND_RUNGS + RUNGS)}, or an inserter's name)")
                out.append((r, None, None, True))
            continue
        if head == "effort":
            try:
                n = _number(rest[0], "effort") if len(rest) == 1 else None
            except ValueError:
                n = None
            if not isinstance(n, int) or n < 0:
                raise ValueError(f"effort {' '.join(rest)}: effort is a whole number of climbs "
                                 "a unit gets, 0 or more")
            out.append(("effort", n, None, None))
            continue
        if head == "would":
            if rest:
                raise ValueError(f"would {' '.join(rest)}: would is one word (a row stopped by "
                                 "an off rung says what that rung would buy)")
            out.append(("would", True, None, None))
            continue
        if not is_rung(head):
            raise ValueError(f"{raw.strip()}: {head} is no rung (one of "
                             f"{', '.join(HAND_RUNGS + RUNGS)}, an inserter's name, accept, "
                             "effort or would)")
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
    """``settings`` as ``parse`` reads them: ``far off, ground weight 2, tier accept``."""
    out = []
    for rung, mode, weight, accept in settings or ():
        if rung == "effort":
            out.append(f"effort {mode}")
            continue
        if rung == "would":
            if mode:
                out.append("would")
            continue
        parts = [rung]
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


def laid(ladder, settings):
    """``ladder`` with ``settings`` laid over it, rung by rung: a new ``Ladder``, the given one
    untouched. A part a setting does not write keeps the ladder's."""
    lad = ladder
    for rung, mode, weight, accept in settings or ():
        if rung == "effort":
            lad = replace(lad, effort=int(mode))
        elif rung == "would":
            lad = replace(lad, would=bool(mode))
        elif rung in RUNGS:
            lad = replace(lad, **{rung: _choice(getattr(lad, rung), mode, weight, accept)})
        elif rung in HAND_RUNGS:
            lad = replace(lad, hands=replace(lad.hands, **{
                rung: _choice(getattr(lad.hands, rung), mode, weight, accept)}))
        elif _is_hand(rung):
            types = dict(lad.hands.types)
            types[rung] = _choice(lad.hands.type_choice(rung), mode, weight, accept)
            lad = replace(lad, hands=replace(lad.hands, types=types))
        else:
            raise ValueError(f"{rung} is no rung")
    return lad


def _choices(ladder):
    """[(rung, Choice)] of every choice ``ladder`` holds, the hands first."""
    out = [(r, getattr(ladder.hands, r)) for r in HAND_RUNGS]
    out += [(n, c) for n, c in sorted(ladder.hands.types.items())]
    return out + [(r, getattr(ladder, r)) for r in RUNGS]


def diff(ladder, base=None):
    """The settings that lay ``base`` (the default ladder) into ``ladder``: what a net file
    records as the ladder its route was laid under. () for the base itself."""
    if base is None:
        from .ladder import Ladder
        base = Ladder()
    out = []
    was = dict(_choices(base))
    for rung, c in _choices(ladder):
        old = was.get(rung, Choice())
        if c == old:
            continue
        out.append((rung, None if c.mode == old.mode else c.mode,
                    None if c.weight == old.weight else c.weight,
                    None if c.accept == old.accept else c.accept))
    for rung in was:
        if _is_hand(rung) and rung not in ladder.hands.types and was[rung] != Choice():
            out.append((rung, "auto", 1.0, False))
    if ladder.effort != base.effort:
        out.append(("effort", ladder.effort, None, None))
    if ladder.would and not base.would:
        out.append(("would", True, None, None))
    # an accept taken back is not a word (accept is only ever set): written as the mode alone
    return tuple((r, m, w, a if a else None) for r, m, w, a in out
                 if not (m is None and w is None and not a))


def routing(ladder):
    """``ladder`` without its accepts and its ``would``: what the search and the climb lay by.
    Two ladders with the same ``routing`` lay the same route; an ``accept`` only changes how a
    shortfall reads, ``would`` what its line says."""
    lad = replace(ladder, would=False) if ladder.would else ladder
    for rung, c in _choices(ladder):
        if c.accept:
            lad = laid(lad, ((rung, None, None, False),))
    return lad


def accepted(ladder):
    """The rungs of ``ladder`` set to ``accept``, in ladder order."""
    return tuple(rung for rung, c in _choices(ladder) if c.accept)


# -- the ladders of a design ----------------------------------------------------------------------
def net_words(net):
    """The settings a flat net's own ``width`` and ``lane`` words are (``elaborate.FlatNet``):
    ``width 4`` is the width rung fixed at 4 lanes, ``lane L`` the lanes rung fixed at L."""
    out = []
    lane = getattr(net, "lane", None)
    if lane in ("L", "R"):
        out.append(("lanes", lane, None, None))
    width = getattr(net, "width", 1) or 1
    if width > 1:
        out.append(("width", int(width), None, None))
    return tuple(out)


def of_flat(flat):
    """({body or instance path: settings}, {net: settings}) the source of ``flat`` writes: its
    ``ladder`` lines (``Flat.ladders``, ``Flat.net_ladders``) and, first, every net's own
    ``width`` and ``lane`` words."""
    modules = {k: tuple(v) for k, v in (getattr(flat, "ladders", None) or {}).items() if v}
    nets = {}
    said = getattr(flat, "net_ladders", None) or {}
    for name, net in getattr(flat, "nets", {}).items():
        got = net_words(net) + tuple(said.get(name, ()))
        if got:
            nets[name] = got
    return modules, nets


def own_base(flat, net, base=None):
    """The default ladder with the own ``width`` and ``lane`` words of ``net`` laid over it (a
    pair ``a|b``: of both its nets): what a net file's ``used`` line is written from, so a net
    under no setting but its own line's words records none."""
    if base is None:
        from .ladder import Ladder
        base = Ladder()
    nets = getattr(flat, "nets", None) or {}
    for name in str(net).split("|"):
        if name in nets:
            base = laid(base, net_words(nets[name]))
    return base


def used(flat, net, ladder):
    """The text of a net file's ``used`` line: what ``ladder`` (the one ``net`` is routed under)
    sets beyond the default and the net's own width and lane words. "" when nothing."""
    return text(diff(ladder, own_base(flat, net)))


def relaid(flat, net, ladder, was):
    """Whether ``net``'s route, laid under the ladder its file's ``used`` line records
    (``was``), is to be laid again under ``ladder``: the two differ in more than an accept
    (``routing``). A line that does not read counts as another ladder."""
    try:
        then = laid(own_base(flat, net), parse(was))
    except ValueError:
        return True
    return routing(then) != routing(ladder)


def _inside(path, scope):
    return bool(scope) and path.startswith(scope + "/")


def resolve(flat=None, build=(), files=None, base=None):
    """{scope: Ladder} for ``ladder.RouteCtx.ladders``: every scope whose ladder is not its
    parent's.

    ``build``: the build script's settings (``route --ladder``); ``flat``: the design (its
    ``ladder`` lines and net words, ``of_flat``); ``files``: {net: settings} of the net files'
    ``# ladder:`` lines. Laid in that order, the later over the earlier: the build's ladder is
    scope ``""``, with the file body's own ``ladder:`` line over it; a module instance's is its
    parent's with its own line over it; a net's is that of the innermost instance it stands in
    with its words, then its file, over it. A pair (``a|b``, two nets on one belt) takes its
    left net's ladder with the right net's own settings over it."""
    if base is None:
        from .ladder import Ladder
        base = Ladder()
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
    net_lad = {}
    for name in sorted(set(nets) | set(files)):
        if "|" in name:
            continue
        net_lad[name] = laid(laid(module_of(name, mods), nets.get(name, ())),
                             files.get(name, ()))
    for pair, (a, b) in sorted((getattr(flat, "pairs", None) or {}).items()):
        own = nets.get(b, ()) + files.get(b, ()) + files.get(pair, ())
        if a in net_lad or own:
            net_lad[pair] = laid(net_lad.get(a) or module_of(a, mods), own)
    for name in sorted(files):
        if "|" in name and name not in net_lad:
            net_lad[name] = laid(module_of(name, mods), files[name])
    for p, lad in mods.items():
        if lad != module_of(p, {q: m for q, m in mods.items() if q != p}):
            out[p] = lad
    for name, lad in net_lad.items():
        if name in mods or lad != module_of(name, mods):
            out[name] = lad
    # one name, two meanings (a net named as a module instance is): the name is the net's, and
    # every net inside the instance gets an entry of its own, so none reads the net's ladder
    # as its module's (``ladder_of`` takes the longest scope that is a prefix)
    names = getattr(flat, "nets", {}) if flat is not None else {}
    for name in [n for n in net_lad if n in out]:
        for m in names:
            if _inside(m, name) and m not in out:
                out[m] = module_of(m, mods)
    return out
