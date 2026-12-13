"""``Options`` as the search's settings (P2, H3): each net's ``routesettings.NetSettings`` and
the short hand kinds the effort allows."""
from __future__ import annotations


def settings_of(options, net: str, scope: str):
    """An ``Options`` value as the carried router's settings for one net (P2, H3): the choices
    of ``routesettings.NetSettings``. Inserter kinds the effort does not name are off; sharing
    follows ``Options.share``."""
    from .carried import handopts, routesettings
    eff = options.effort.of(net, scope)
    far = handopts.Choice("last")
    types = {}
    allowed = tuple(eff.inserters)
    if allowed:
        for name in handopts.RUNGS + ("long-handed-inserter",):
            if name not in allowed:
                types[name] = handopts.Choice("off")
        if "long-handed-inserter" not in allowed:
            far = handopts.Choice("off")
    share = handopts.Choice("auto" if options.share.of(net, scope) else "off")
    return routesettings.NetSettings(hands=handopts.Settings(types=types, far=far),
                                     ground=handopts.Choice("negotiate"), share=share)


def _hands_allow(options, scope_nets):
    """The short hand kinds the effort allows, or None for every kind (P2)."""
    from .carried import handopts
    out = None
    for net, scope in scope_nets:
        eff = options.effort.of(net, scope)
        if eff.inserters:
            kinds = {n for n in eff.inserters if "long" not in n}
            out = kinds if out is None else out | kinds
        else:
            return None
    return None if out is None else [n for n in handopts.RUNGS if n in out]


def pose(options, cat, out):
    """The settings of call ``out`` (``Carried``) for its groups: each net's settings, the hand
    kinds allowed, the underground tier, the nets that may not go underground, the costs (P2, H3,
    N2). (``crossing.to_carried``'s settings block, as it was.)"""
    scopes = [(g.name, g.scope) for g in out.groups.values()]
    base = settings_of(options, "", "")
    ns = {"": base}
    for net, scope in scopes:
        s = settings_of(options, net, scope)
        if s != base:
            ns[net] = s
    out.net_settings = ns
    out.hands_allow = _hands_allow(options, scopes)
    tiers = [t for n, s in scopes for t in options.effort.of(n, s).tier]
    out.ug = next((t for t in ("turbo", "blue", "red") if t in tiers), "yellow")
    # going underground is off (P2) for a net whose effort does not ask for it. The search is
    # priced off tunnels, and `from_carried` takes a route that still tunnels as not found: the
    # carried search has no way to refuse a tunnel outright
    out.no_ground = frozenset(n for n, s in scopes if not options.effort.of(n, s).ground)
    if out.no_ground:
        out.costs = {"ug": 1000.0}
    # an inserter moving a net along (a carry hand) passes what one inserter passes (N2)
    hand = max(cat.inserter_throughput(n) for n in ("fast-inserter", "inserter")
               if cat.has_entity(n))
    if any(g.total > hand for g in out.groups.values()):
        out.costs = dict(out.costs, carry=None, long_carry=None)

