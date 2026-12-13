"""The ``asks`` step: a design -> its ask table (A1-A9).

- A2: figures are taken at nominal machine speed (``fk.asks.nominal``).
- A5: ``rate=`` on a consumer is its figure; on a driver it is what the connection supplies.
  Where a net crosses from one module to another the port on each side has its own figure; the
  toolkit does not reconcile them.
- A6: every connection has a figure, written or derived by policy. An intermittent connection
  states its rate, is owed it alone, and is left out of the net's total. ``rate=0`` means only
  joining is owed.
- A8: the table is the same whether a unit is later judged alone or in place: it is computed for
  the whole design, once.
- A9: a consumer with no figure that shares its net with other consumers is reported, with the
  advice to write ``rate=``, and is owed joining only.
"""
from __future__ import annotations

from . import policy as _policy
from .table import AskTable

__all__ = ["asks"]


def asks(design, *, policy=_policy.automatic, catalog=None, not_flowing=()) -> AskTable:
    """The ask table of a design."""
    # TEST: A1 a figure is a capacity requirement: it does not change with what else is routed
    # TEST: A5 the two sides of a module crossing keep their own figures
    # TEST: A6 every connection has a row; an intermittent one is outside the total
    # TEST: A8 a unit judged alone and in place is graded against the same rows
    # TEST: A9 the report names the consumer and advises rate=
    from ..report import Finding
    from .table import AskRow, AskNet, PORT, POLICY
    idle = set(not_flowing)
    rates = {}

    def machine(key):
        if key not in rates:
            from . import nominal
            from ..facts.catalog import Catalog
            nonlocal catalog
            catalog = catalog or Catalog.load()
            rates[key] = nominal.machine_rates(design.layout, design.layout.entities[key], catalog)
        return rates[key]
    rows, nets, found, lines = [], [], [], []
    for path in sorted(design.nets):
        net = design.nets[path]
        own, from_port = {}, set()
        for c in net.connections:
            port = design.ports.get(c.port)
            if path in idle or (port is not None and port.machine in idle):   # Y11
                own[c.port] = 0.0
            elif c.rate is not None:                                            # A5
                own[c.port] = float(c.rate)
            elif port is not None and port.machine and not port.rate_written:   # M20, A2
                # the machine's rate of what this connection carries on this net
                r = machine(port.machine)
                own[c.port] = sum(abs(r.get(i.split("@")[0], 0.0)) for i in c.items) \
                    * (c.duty if c.duty is not None else 1.0)
                from_port.add(c.port)
            elif port is not None and port.rate is not None:                    # A5
                own[c.port] = float(port.rate) * (c.duty if c.duty is not None else 1.0)
                from_port.add(c.port)
            else:
                own[c.port] = None
        got = policy(net, own)
        nets.append(AskNet(path, float(got["total"]), got["supply"], got["need"]))
        for c in sorted(net.connections, key=lambda c: c.port):
            figure, source = got["figures"].get(c.port, (0.0, POLICY))
            if source == POLICY and c.port in from_port:
                source = PORT
            rows.append(AskRow(path, c.port, c.role, tuple(c.items), float(figure), source,
                               c.intermittent, own.get(c.port)))
            lines.append(f"{path:24} {c.role:8} {c.port:32} {figure:8.3f}/s {source}"
                         + (" intermittent" if c.intermittent else ""))
        for p in got.get("joining_only", ()):                                    # A9
            found.append(Finding("no-rate", p, f"a consumer of {path} with no rate, beside other "
                                 "consumers: only joining is owed", line=net.line, step="asks",
                                 advice=f"write rate= on {p}", warning=True))
        lines.append(f"{path:24} total    {got['total']:.3f}/s")
    return AskTable(rows=tuple(rows), nets=tuple(nets), findings=tuple(found),
                    lines=tuple(lines))
