"""Power ports and power net ids (M19, M26, M31).

Every module has one power port, which need not be written; a switch module has two written
power ports, each a copper connector on a named entity (M19). A power net is written only to
reach a switch's port; every other power port is in its parent's power net. The compile gives each
power port a net id, and two things are electrically apart exactly when their ids differ (M26).
The power cover takes the ids as input (M31, Q6).
"""
from __future__ import annotations

from ..report import Finding
from .model import PowerNet, POWER

__all__ = ["assign", "id_of_entity", "ids_of_layout", "switches_of"]


def _ref_port(scope, ref):
    base = scope
    for name, _ in ref.parts:
        base = f"{base}/{name}" if base else name
    return f"{base}.{ref.port or 'power'}"


def assign(instances, ports, power_lines):
    """(PowerNet values, {power port path: net id}, findings). Ids are stable: the top level's
    net is 0, and each written power net takes the next id in the order of its path.

    ``power NAME: SOURCE -> TARGET`` (M26): TARGET's power port is in the net NAME, apart from
    its parent's; SOURCE is the switch port that net is reached through. A switch's other
    written power port stays in its parent's net unless a power line names it too.
    """
    # TEST: M26 two things are electrically apart exactly when their ids differ
    # TEST: M19 a module with no written power port has one
    found = []
    powers = {p: port for p, port in ports.items() if port.kind == POWER}
    written = {}                                # power port path -> (net name, switch port)
    for scope, line in sorted(power_lines, key=lambda sl: (sl[0], sl[1].name)):
        name = f"{scope}/{line.name}" if scope else line.name
        src, dst = _ref_port(scope, line.source), _ref_port(scope, line.target)
        for p in (src, dst):
            if p not in powers:
                found.append(Finding("no-port", p, "no such power port", line=line.line,
                                     step="elaborate"))
        if src in powers and dst in powers:
            written[dst] = (name, src)
            written[src] = (name, src)
    ids, names, switch = {}, {"": 0}, {}
    for name, sw in sorted(set(written.values())):
        names[name] = len(names)
        switch[name] = sw

    def net_of(path):
        """The net name of a power port: written, else its parent instance's."""
        if path in written:
            return written[path][0]
        inst = ports[path].instance
        if not inst:
            return ""
        parent = instances[inst].parent or ""
        own = f"{parent}.power"
        # the parent's own default power port; a parent with only written (switch) ports is
        # itself in its parent's net
        while own not in powers and parent:
            parent = instances[parent].parent or ""
            own = f"{parent}.power"
        return net_of(own) if own in powers and own != path else ""

    members = {}
    for p in sorted(powers):
        n = net_of(p)
        ids[p] = names[n]
        members.setdefault(n, []).append(p)
    nets = tuple(PowerNet(i, n or "main", tuple(members.get(n, ())), switch.get(n))
                 for n, i in sorted(names.items(), key=lambda kv: kv[1]))
    return nets, ids, found


def id_of_entity(design, key: str) -> int:
    """The power net id of an entity of the layout: its instance's power port's id. An entity of
    a Literal belongs to the module that holds the Literal."""
    path = key.rsplit("/", 1)[0] if "/" in key else ""
    while True:
        pid = design.power.get(f"{path}.power")
        if pid is not None:
            return pid
        if not path:
            return 0
        path = path.rsplit("/", 1)[0] if "/" in path else ""


def ids_of_layout(design, layout) -> dict:
    """{entity key: power net id} for every entity of a layout that belongs to an instance: what
    the power cover takes as input (M31)."""
    from ..layout.record import owner_kind
    return {k: id_of_entity(design, k) for k, e in layout.entities.items()
            if owner_kind(e.owner) == "instance"}


def switches_of(design) -> tuple:
    """((switch entity key, connector, power net id), ...) for every written power port: what
    the power cover serves with a copper wire to that side of the switch (Q12)."""
    return tuple((p.entity, p.connector, design.power[path])
                 for path, p in sorted(design.ports.items())
                 if p.kind == POWER and p.entity is not None)
