"""Small stand-ins for the oracle and corpus tests: a design with top-level nets, a layout in its
hierarchy, an ask table, oracle measurements from scripted figures, and an oracle that counts
ticks without a game. No game, no network."""
from types import SimpleNamespace

from fk.asks.table import AskRow
from fk.design.model import CONSUMER, DRIVER
from fk.judge.table import JudgeRow
from fk.oracle.oracle import Measurement


def design(top_ports=(), name="d"):
    """A design whose top level names ``top_ports`` in one net (``top_ports`` of the oracle)."""
    root = SimpleNamespace(name="root")
    root.root = root
    net = SimpleNamespace(scope="", connections=tuple(SimpleNamespace(port=p) for p in top_ports))
    return SimpleNamespace(name=name, root=root, nets={"n": net})


def layout_of(d):
    """A layout already in the design's hierarchy (``adopt`` returns it as it is)."""
    return SimpleNamespace(name="routed", node=SimpleNamespace(root=d.root))


def ask(port, role=CONSUMER, figure=1.0, *, net="n", items=("iron-plate",), intermittent=False):
    return AskRow(net, port, role, tuple(items), float(figure), "written", intermittent)


def table(*rows):
    return SimpleNamespace(rows=tuple(rows))


def row(port, got, role=CONSUMER, asked=1.0, *, net="n", intermittent=False, alone=None):
    """A measured row: ``got`` in ``together`` (``alone`` for an intermittent one)."""
    if intermittent:
        return JudgeRow(net, port, role, asked, got if alone is None else alone, None,
                        True, True, True)
    return JudgeRow(net, port, role, asked, None, got, True, got is not None and got > 0, False)


def measurement(*rows, ticks=3600, findings=()):
    return Measurement(rows=tuple(rows), ticks=ticks, game_version="2.1.27",
                       findings=tuple(findings))


def judged(*nets):
    """A judge result with nets ``(name, connected)``."""
    return SimpleNamespace(nets=tuple(SimpleNamespace(net=n, connected=c, reason="")
                                      for n, c in nets),
                           rows=(), verdict=SimpleNamespace(complete=True))


def entry(name="e", own=()):
    return SimpleNamespace(name=name, own=tuple(own))


class WindowOracle:
    """What ``fk.oracle.oracle._windows`` calls on an oracle: ``advance`` and ``measured``,
    the measurements scripted one per window."""

    def __init__(self, windows):
        self.windows = list(windows)
        self.advanced = []
        self.taken = 0

    def advance(self, ticks, *, warmup=False):
        self.advanced.append((ticks, warmup))

    def measured(self, design, table, *, placement=None):
        m = self.windows[min(self.taken, len(self.windows) - 1)]
        self.taken += 1
        return m
