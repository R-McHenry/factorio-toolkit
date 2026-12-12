"""fkcore.commands: the commands that read one source file, as functions (SPEC B7).

``fk check FILE``, ``fk rates FILE``, ``fk explain FILE INST``, ``fk contract FILE`` and ``fk
render FILE.fkp`` each elaborate a file and report on it. Here each is a function that returns
its result as data, with ``lines()`` beside for the text the command prints; ``__main__``
parses the arguments, calls the function and prints.

The build's own commands are functions in the modules that own their work: ``script.build``
and ``script.write_python`` (``fk build``, ``fk to-python``), ``togame.run`` (``fk diff``,
``fk apply``), ``design.status``, ``design.hold``, ``design.unhold``, ``design.unroute``,
``design.seed_net`` and ``design.seeds`` (``fk status``, ``hold``, ``unhold``, ``unroute``,
``seed``, ``seeds``).

A file that does not read raises what its reader raises (``lang.FkSyntaxError``,
``elaborate.ElabError``, ``surface.SurfaceError``, ``OSError``); a request the file cannot
answer raises ``CommandError``.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from . import avail as availmod
from . import compose, expand, fkp, rates
from . import size as sizemod
from .catalog import Catalog
from .elaborate import advice, elaborate_file

__all__ = ["CommandError", "flat_of", "Checked", "check", "Rated", "rates_of", "explain",
           "Contract", "contract", "render"]


class CommandError(Exception):
    """The file reads, and cannot answer what was asked (no such instance, a model that does
    not solve)."""


def fkp_path(path):
    """The layout beside a source file."""
    return os.path.splitext(path)[0] + ".fkp"


def flat_of(path, cat=None, layout=None):
    """The file's netlist; its ``n=auto`` rows sized as the build's size step sizes them (with
    the surface file beside it, when that places it), the Sizing on ``flat._sizing``."""
    # inserter=any chooses from out/; one design read, nothing laid for the game, so not a
    # build's strict any
    availmod.use(os.path.dirname(os.path.abspath(path)), strict=False)
    if layout is None and os.path.exists(fkp_path(path)):
        layout = fkp.load(fkp_path(path))
    cat = cat or Catalog.load()
    flat = elaborate_file(path, cat, layout=layout)
    if sizemod.has_auto(flat):
        flat, sz, note = sizemod.size_file(path, cat, layout)
        flat._sizing = (sz, note)
    return flat


def _alone(path, flat, cat, module=None):
    """A file that places nothing and defines a sealed module: that module alone, as ``fk
    alone`` builds it, each open in-port an unlimited supply and each open out-port a sink.
    -> (the flat to model, the report's title), or (``flat``, None) for a file modelled as
    written."""
    from . import alone
    if flat.insts and not module:
        return flat, None
    try:
        got = alone.flat_alone(path, cat, module)
    except alone.AloneError as exc:
        raise CommandError(str(exc)) from None
    if got is None:
        return flat, None
    alone_flat, mod = got
    view, ins, outs = rates.open_ports(alone_flat)
    return view, (f"{mod} alone ({os.path.basename(path)} places nothing: its sealed module as "
                  f"fk alone builds it, {rates.open_ports_line(ins, outs)})")


def _own_checks(flat, alone_title):
    """The netlist's findings; for a module alone its open ports are the premise, not one."""
    if not alone_title:
        return list(flat.checks)
    return [c for c in flat.checks if not (getattr(c, "code", "") == "port"
                                           and "not wired yet" in getattr(c, "msg", ""))]


def _stacks(path, flat, cat):
    """A line per Stack: its box, the way it grows and its head, as the layout lays the file
    now."""
    if not getattr(flat, "stacks", None):
        return []
    previous = fkp.load(fkp_path(path)) if os.path.exists(fkp_path(path)) else None
    try:
        lay, _notes = expand.expand_factory(flat, cat, previous)
    except Exception as exc:                 # noqa: BLE001 - check warns, never stops
        return [f"stack (no boxes: the layout failed: {exc})"]
    return [expand.stack_line(flat, lay, p, cat)
            for p in sorted(flat.stacks, key=fkp.natural_key)]


# -- fk check --------------------------------------------------------------------------------------
@dataclass
class Checked:
    """``check``'s result. ``title``: the factory, or the module alone. ``flat``: the netlist.
    ``checks``: its findings. ``advice``: the advice lines. ``stacks``: a line per Stack."""
    title: str
    flat: object
    checks: list = field(default_factory=list)
    advice: list = field(default_factory=list)
    stacks: list = field(default_factory=list)

    def lines(self):
        return ([f"check {self.title}: {len(self.flat.machines)} machines, "
                 f"{len(self.flat.nets)} nets, {len(self.checks)} check lines"]
                + [f"  {c}" for c in self.checks] + [f"  advice {a}" for a in self.advice]
                + [f"  {s}" for s in self.stacks])


def check(path, module=None, cat=None) -> Checked:
    """``fk check FILE``: the file elaborated, and what its netlist finds. ``module``: for a
    file that places nothing, which of its sealed modules to check alone."""
    cat = cat or Catalog.load()
    flat, alone_title = _alone(path, flat_of(path, cat), cat, module)
    return Checked(alone_title or flat.name, flat, _own_checks(flat, alone_title),
                   list(advice(flat)), _stacks(path, flat, cat))


# -- fk rates --------------------------------------------------------------------------------------
@dataclass
class Rated:
    """``rates_of``'s result. ``flat``, ``model``: the netlist and its nominal rate model
    (``rates.solve``). ``title``: what the report is headed. ``sizing``: (report lines,
    findings, note) of the ``n=auto`` rows, or None. ``limits``: the circuit limits' lines.
    ``chains``: {instance: its chain lines}. ``checks``: the netlist's findings. ``alone``:
    the file is modelled as a module alone. ``routed``: (report lines, findings, the hands'
    note) on the layout as last laid out, or None when it has no routes (``no_routes`` says
    which file)."""
    flat: object
    model: object
    title: str
    sizing: tuple | None = None
    limits: list = field(default_factory=list)
    chains: dict = field(default_factory=dict)
    checks: list = field(default_factory=list)
    alone: str | None = None
    routed: tuple | None = None
    no_routes: str | None = None
    stem: str = ""

    def lines(self):
        out = []
        if self.sizing is not None:
            lines, checks, note = self.sizing
            out += [lines[0], f"  sized {note}; the build's size step writes out/size.txt, "
                              "what each count serves"]
            out += [f"  {c}" for c in checks] + [""]
        out.append(rates.report(self.model, self.title))
        if self.limits:
            out += ["limits:"] + [f"  {ln}" for ln in self.limits]
        for rows in self.chains.values():
            out += [""] + ["  " + line for line in rows]
        if self.checks:
            out += ["", "  checks"] + [f"  {c}" for c in self.checks]
        if self.alone:
            out += ["", f"  no routed rates for a module alone: fk lab {self.stem} builds it "
                        f"with those stand-ins, and fk lab {self.stem} --measure 60 shows this "
                        "model beside the game"]
        elif self.routed is None:
            out += ["", f"  no routed rates: {self.no_routes} has no routes yet (fk build lays "
                        "them; then this shows the lanes and inserters as laid)"]
        else:
            lines, checks, note = self.routed
            out += ["", f"{lines[0]}; on {self.no_routes} as last laid out"] + list(lines[1:])
            if checks:
                out += ["", "  routed checks"] + [f"  {c}" for c in checks]
            out.append(f"  {note}")
        return out


def rates_of(path, *, module=None, share="appetite", unbounded=(), chain=(), hand=None,
             bulk_hand=None, cat=None) -> Rated:
    """``fk rates FILE``: the nominal rate model of the file's netlist, and the routed rates
    on ``FILE.fkp`` as the last build laid it out. ``share``, ``unbounded``: ``rates.solve``'s.
    ``chain``: instances whose chain is shown. ``hand``, ``bulk_hand``: the hand sizes of the
    routed rates; None takes the force's as the last diff saved them (``out/force.json``
    beside the file), else 1. ``CommandError`` for a model that does not solve or an instance
    that is not there."""
    from . import circuits
    cat = cat or Catalog.load()
    flat, alone_title = _alone(path, flat_of(path, cat), cat, module)
    unbounded = [n for n in unbounded if n]
    try:
        model = rates.solve(flat, share=share, unbounded=unbounded)
    except ValueError as exc:
        raise CommandError(str(exc)) from None
    got = Rated(flat, model, (alone_title or flat.name)
                + (f" (unbounded: {', '.join(unbounded)})" if unbounded else ""),
                alone=alone_title, stem=os.path.splitext(os.path.basename(path))[0],
                no_routes=os.path.basename(fkp_path(path)))
    sizing = getattr(flat, "_sizing", None)
    if sizing is not None:
        sz, note = sizing
        lines, checks = sizemod.report(sz, cat)
        got.sizing = (lines, checks, note)
    got.limits = circuits.limit_lines(flat)
    for inst in [p for p in chain if p]:
        if inst not in flat.insts:
            raise CommandError(f"no instance {inst}")
        got.chains[inst] = rates.chain(model, inst)
    got.checks = _own_checks(flat, alone_title)
    if not alone_title:
        got.routed = _routed(path, flat, model, cat, hand, bulk_hand)
    return got


def _routed(path, flat, model, cat, hand, bulk):
    """The routed rates of the netlist on the layout beside the file, as the build's second
    ``report_rates`` shows them. -> (lines, findings, the hands' note), or None when the
    layout has no routes."""
    from . import routed
    from . import steps as stepsmod
    lay = fkp.load(fkp_path(path)) if os.path.exists(fkp_path(path)) else None
    if lay is None or not any(e.owner.startswith("~") for e in lay.entities.values()):
        return None
    note = "inserter hands as given"
    if hand is None or bulk is None:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(path)), "out",
                                   "force.json"), encoding="utf-8") as fh:
                saved = json.load(fh)
            note = (f"inserter hands {saved['hand']}, bulk {saved['bulk_hand']} (the force's at "
                    "the last diff, out/force.json)")
        except (OSError, ValueError, KeyError, TypeError):
            saved = {}
            note = "inserter hands 1 (no diff has saved the force's yet; --hand N sets them)"
        hand = hand or int(saved.get("hand", 1))
        bulk = bulk or int(saved.get("bulk_hand", 1))
    r_ = stepsmod.routed_rates(flat, lay, cat, model, hand=hand, bulk_hand=bulk)
    try:
        table = stepsmod.asks(flat, cat)       # the port rows off their edge belts
    except Exception:                          # noqa: BLE001 - a view no table is worked for
        table = None
    lines, checks = routed.report(r_, None, table, cat)
    return lines, checks, note


# -- fk explain, fk contract, fk render ------------------------------------------------------------
def explain(path, inst, cat=None) -> str:
    """``fk explain FILE INST``: how an instance expands and lays out, or (for a net's name)
    the net and what limits it. -> the text. ``CommandError`` when the file has neither."""
    cat = cat or Catalog.load()
    flat = flat_of(path, cat)
    previous = fkp.load(fkp_path(path)) if os.path.exists(fkp_path(path)) else None
    lay, _notes = expand.expand_factory(flat, cat, previous)
    net = inst.replace(".", "/")
    if inst not in flat.insts and net in flat.insts:
        inst = net                              # fe_line.m as the source writes it
    if inst not in flat.insts and net in flat.nets:
        return expand.explain_net(flat, net)
    if inst not in flat.insts:
        raise CommandError(f"no instance {inst}")
    return expand.explain(flat, lay, inst, cat)


@dataclass
class Contract:
    """``contract``'s result: ``name``, the factory; ``rows``, a line per sealed instance."""
    name: str
    rows: list = field(default_factory=list)

    def lines(self):
        return [f"contract {self.name}: {len(self.rows)} sealed instances"] \
            + [f"  {r}" for r in self.rows]


def contract(path, cat=None) -> Contract:
    """``fk contract FILE``: what each sealed instance asks and gives at its ports, by the
    nominal rate model. ``CommandError`` for a model that does not solve."""
    from . import contract as contractmod
    flat = flat_of(path, cat)
    try:
        model = rates.solve(flat)
    except ValueError as exc:
        raise CommandError(str(exc)) from None
    return Contract(flat.name, list(contractmod.contract(flat, model)))


def render(path, cat=None) -> str:
    """``fk render FILE.fkp``: the layout drawn as text, its whole plot."""
    cat = cat or Catalog.load()
    lay = fkp.load(path)
    x0, y0, x1, y1 = lay.box
    surface = fkp.loads(f"fkp 2 surface view\nplot {lay.name} origin 0,0 rot 0 box {x0},{y0} "
                        f"{x1},{y1}\n")
    return compose.render(compose.compose(surface, {lay.name: lay}, cat), cat,
                          (x0, y0, x1, y1))
