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
