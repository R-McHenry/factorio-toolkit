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
- N10: a sushi net's rates are not asked: every row is 0, owed joining only.
- M34: no ask passes through a buffer's port: outside, what goes in is a sink and what comes out
  a supply, each with no rate unless one is written; inside, its in ports are supply.
- M35: a machine's rate of an item is read by the item's full name, quality included.
"""
from __future__ import annotations

from . import policy as _policy
from .table import AskTable

__all__ = ["asks"]


from ..design.model import DRIVER


def asks(design, *, policy=_policy.automatic, catalog=None, not_flowing=()) -> AskTable:
    """The ask table of a design."""
    # TEST: A1 a figure is a capacity requirement: it does not change with what else is routed
    # TEST: A5 the two sides of a module crossing keep their own figures
    # TEST: A6 every connection has a row; an intermittent one is outside the total
    # TEST: A8 a unit judged alone and in place is graded against the same rows
    # TEST: P1 a Stack whose product leaves by its last cell: every take and mate has a figure
    # TEST: A9 the report names the consumer and advises rate=
    # TEST: N10 every row of a sushi net is 0, joining; its total is 0 and its line says so
    # TEST: M34 a need behind a buffer's in port does not pass to the net that feeds it; a
    #       supply behind its out port does not pass out; inside, its in port is a supply
    # TEST: M35 a machine port of iron-plate@rare is asked the machine's rare plates only
    from ..report import Finding
    from .table import AskRow, AskNet, PORT, POLICY, JOINING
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
    # Where nets meet at a port (J7), the port passes on what stands behind it: as a driver of
    # one net it has the supply of the net it is a consumer of, and as a consumer the need of
    # the net it drives. So a net that only joins module boundaries still has P1's figures.
    as_driver, as_consumer = {}, {}
    for np, n in design.nets.items():
        for c in n.connections:
            (as_driver if c.role == DRIVER else as_consumer).setdefault(c.port, []).append(np)

    def stated(np, c):
        """A connection's own figure where one is stated: (True, figure) or (False, None)."""
        port = design.ports.get(c.port)
        # Y11: idle holds net paths and port paths (edit.not_flowing); an entity key is taken too
        if np in idle or c.port in idle or (port is not None and port.machine in idle):
            return True, 0.0
        if c.rate is not None:                                                  # A5
            return True, float(c.rate)
        duty = c.duty if c.duty is not None else 1.0
        if port is not None and port.machine and not port.rate_written:         # M20, A2
            r = machine(port.machine)       # the machine's rate of what this connection carries
            # M35: an item at another quality is another item, so by its full name
            return True, sum(abs(r.get(i, 0.0)) for i in c.items) * duty
        if port is not None and port.rate is not None:                          # A5
            return True, float(port.rate) * duty
        return False, None

    memo = {}

    def supply(np, seen=()):
        """What a net's drivers can put into it: a sum, or None where a source has no rate."""
        if ("s", np) in memo:
            return memo["s", np]
        total = 0.0
        for c in design.nets[np].drivers():
            v = out_of(np, c, seen + (np,))
            if v is None:
                total = None
                break
            total += v
        memo["s", np] = total
        return total

    def need(np, seen=()):
        """What a net's consumers need of it. A consumer with no need of its own beside others
        adds nothing; where no consumer of the net has a need (the chain ends at a sink with no
        rate), the need is unknown (None) and the net's consumers take what is supplied (A9)."""
        if ("n", np) in memo:
            return memo["n", np]
        got = [need_of(np, c, seen + (np,))
               for c in design.nets[np].consumers() if not c.intermittent]
        known = [g for g in got if g is not None]
        total = sum(known) if known or not got else None
        memo["n", np] = total
        return total

    def buffer(c):
        """M34: a buffer's port passes no ask: outside, what goes in is a sink and what comes
        out a supply; inside, its in ports are supply."""
        return design.buffer_of(c.port) is not None

    def out_of(np, c, seen=()):
        ok, v = stated(np, c)
        if ok:
            return v
        if buffer(c):
            return None                 # a supply with no rate, from outside or inside (M34)
        ups = [m for m in as_consumer.get(c.port, ()) if m != np and m not in seen]
        if not ups:
            # a module's own edge port that nothing outside feeds brings nothing in; a port on
            # an entity (a chest) or an end of the design itself is a source with no rate (P1)
            port = design.ports.get(c.port)
            inner = port is not None and port.kind == "edge" and port.instance and \
                design.nets[np].scope == port.instance
            return 0.0 if inner else None
        got = [supply(m, seen) for m in ups]
        return None if any(g is None for g in got) else sum(got)

    def need_of(np, c, seen=()):
        ok, v = stated(np, c)
        if ok:
            return v
        downs = [] if buffer(c) else \
            [m for m in as_driver.get(c.port, ()) if m != np and m not in seen]
        if not downs:
            return None
        got = [need(m, seen) for m in downs]
        known = [g for g in got if g is not None]
        return sum(known) if known else None

    for path in sorted(design.nets):
        net = design.nets[path]
        said = f' limited "{net.limit}"' if net.limit is not None else ""
        if net.sushi:
            # N10: a sushi net owes joining only; its rates are not asked
            nets.append(AskNet(path, 0.0, None, None))
            for c in sorted(net.connections, key=lambda c: c.port):
                rows.append(AskRow(path, c.port, c.role, tuple(c.items), 0.0, JOINING,
                                   c.intermittent, None))
                lines.append(f"{path:24} {c.role:8} {c.port:32} {0.0:8.3f}/s {JOINING}")
            lines.append(f"{path:24} sushi: joining only, its rates are not asked{said}")
            continue
        own, from_port = {}, set()
        for c in net.connections:
            ok, v = stated(path, c)
            if ok:
                own[c.port] = v
                port = design.ports.get(c.port)
                if c.rate is None and path not in idle and not (port and port.machine in idle):
                    from_port.add(c.port)
            else:
                own[c.port] = out_of(path, c, (path,)) if c.role == DRIVER \
                    else need_of(path, c, (path,))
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
        lines.append(f"{path:24} total    {got['total']:.3f}/s{said}")
    return AskTable(rows=tuple(rows), nets=tuple(nets), findings=tuple(found),
                    lines=tuple(lines))
