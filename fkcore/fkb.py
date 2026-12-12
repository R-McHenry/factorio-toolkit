"""fkcore.fkb: the ``.fkb`` build script, read (SPEC B5).

A ``.fkb`` file is a build written one step a line, straight-line, no control flow::

    read_surface    nauvis
    elaborate
    place
    route           --only stale --hand any
    cover power     --pole any
    floorplan
    report_checks
    write_layout

``parse`` reads the text into ``Line`` values; ``fkcore.script.calls`` turns those into the
calls of a ``Build`` and ``fkcore.script.run_fkb`` runs them. ``stop_on <code ...>`` lines
(anywhere in the script) name the finding codes that stop the build. An ``unread
hand=KIND pole=KIND`` line (anywhere too) says what ``any`` takes while no stock was read. The steps after a
``later:`` line run once the rest has run; what they find is reported and never stops the
build, and they only read the layout.

A line's words are the step's positional words and its options: ``--key value`` or a bare
``--flag`` (``opts``). ``with_options`` adds options to the lines of a step for one build.
The game lines (``diff``, ``apply``, ``report_bom --stock live``) are ``fkcore.togame``'s:
``fk diff`` and ``fk apply`` run them on a written layout.
"""
from __future__ import annotations

import shlex
from dataclasses import dataclass

from . import steps as stepsmod

__all__ = ["FkbError", "Line", "parse", "opts", "count", "with_options", "game_line", "at",
           "stop_code", "STEPS", "GAME_STEPS", "SOURCE", "LAYOUT", "NOT_LATER"]

#: a step called wrongly, or a malformed script: ``steps.StepError``
FkbError = stepsmod.StepError

#: every step a script line may name
STEPS = ("read_surface", "read_terrain", "run_models", "elaborate", "size", "asks",
         "report_rates", "place", "judge", "ends", "seed", "unroute", "hold", "route", "hands",
         "tier", "cover_power", "cover_robots", "cover_beacons", "floorplan", "report_checks",
         "report_bom",
         "write_layout", "diff", "apply", "stop_on", "unread")
#: the steps that only read source
SOURCE = ("read_surface", "read_terrain", "run_models", "elaborate", "size", "stop_on",
          "unread")
#: the steps that leave layouts
LAYOUT = ("place", "route", "hands", "tier", "cover_power", "cover_robots", "cover_beacons")
#: the steps a ``later:`` section may not hold: they lay out, write or paste
NOT_LATER = tuple(s for s in SOURCE if s != "stop_on") + LAYOUT + (
    "floorplan", "write_layout", "diff", "apply")
#: SPEC B2, B3: the steps that read or write a game. ``fk diff`` and ``fk apply`` run them
GAME_STEPS = ("diff", "apply")

_HANDS = ("hand", "bulk_hand")
#: the options each step takes (SPEC B16: any other is a misuse of the call, never ignored).
#: ``unread`` is not checked: its options are families
OPTIONS = {
    "read_surface": (), "read_terrain": ("reach",), "run_models": (), "elaborate": (),
    "size": ("payback",), "asks": (), "report_rates": _HANDS, "place": ("overlap",),
    "judge": _HANDS + ("capped",), "ends": (), "seed": ("factory",),
    "unroute": ("factory",), "hold": ("factory",),
    "route": ("only", "effort", "hand", "module", "again", "ug", "group_budget",
              "group_max", "first", "skip", "retry_failed", "failed", "area", "compiled",
              "reuse_lab", "compile", "pipe", "store", "keep", "avoid", "within", "cost",
              "ladder", "settings", "hands", "try", "for"),
    "hands": _HANDS + ("allow", "downgrade"),
    "tier": _HANDS + ("allow", "all", "downgrade", "yellow", "red", "blue", "turbo"),
    # the covers: a retired option (cover robots --fresh/--storage/--trim, cover power --fresh)
    # is let through to the step, whose error says what replaced it
    "cover_power": ("pole", "robust", "seed", "area", "trim", "flat", "check", "fresh"),
    "cover_robots": ("mode", "roboport", "fresh", "storage", "trim"),
    "cover_beacons": ("beacon",),
    "floorplan": ("bridge_power",), "report_checks": ("checks",), "report_bom": ("stock",),
    "write_layout": (), "stop_on": (),
    "diff": ("scope", "confirm", "yes", "over_foreign"),
    "apply": ("scope", "confirm", "yes", "over_foreign", "hold", "relay_hands"),
}


def check_opts(cmd, args):
    """Raise ``FkbError`` for an option ``cmd`` does not take (a misspelt or retired one
    would otherwise be read by nothing and the step run as if it were not there)."""
    known = OPTIONS.get(cmd)
    if known is None:
        return
    bad = [str(a)[2:] for a in args
           if str(a).startswith("--") and str(a)[2:].replace("-", "_") not in known]
    if not bad:
        return
    takes = ("takes " + ", ".join("--" + k.replace("_", "-") for k in known)) if known \
        else "takes no options"
    raise FkbError(f"{cmd}: no option {', '.join('--' + b for b in bad)} ({cmd} {takes})")


@dataclass
class Line:
    n: int
    cmd: str                 # the step name: "route", "cover_power", ...
    args: list
    text: str
    later: bool = False      # after `later:`, off the critical path (never stops a paste)


def parse(text, path="<fkb>") -> list:
    """The script's lines. The steps after a ``later:`` line run once the rest has run; what
    they find is reported and never stops the build, and one that fails says so in its report.
    They only read the layout, so a layout step there is a script error."""
    out, later = [], False
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line == "later:":
            later = True
            continue
        t = shlex.split(line)
        cmd, args = t[0], t[1:]
        if cmd == "cover":
            if not args or args[0] not in ("power", "robots", "beacons"):
                raise FkbError(f"{path}:{n}: cover power|robots|beacons")
            cmd, args = f"cover_{args[0]}", args[1:]
        if cmd not in STEPS:
            raise FkbError(f"{path}:{n}: unknown step {t[0]!r} (steps: "
                            + ", ".join(sorted(s.replace('_power', ' power')
                                               .replace('_robots', ' robots') for s in STEPS)) + ")")
        if later and cmd in NOT_LATER:
            raise FkbError(f"{path}:{n}: {t[0]} changes the layout or the game; it goes before "
                            "`later:`, whose steps only report")
        out.append(Line(n, cmd, args, line, later))
    return out


def opts(args, **defaults):
    """--key value / --flag options -> dict (values stay strings)."""
    out, i = dict(defaults), 0
    while i < len(args):
        a = args[i]
        if a.startswith("--"):
            key = a[2:].replace("-", "_")
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                out[key] = args[i + 1]
                i += 2
            else:
                out[key] = True
                i += 1
        else:
            out.setdefault("_", []).append(a)
            i += 1
    return out


def count(o, key, lo=0):
    """An option that must be a whole number (``--red 20``) -> int, None when not given."""
    v = o.get(key)
    if v is None:
        return None
    flag = "--" + key.replace("_", "-")
    if v is True:
        raise FkbError(f"{flag} needs a number")
    try:
        n = int(v)
    except ValueError:
        raise FkbError(f"{flag} needs a whole number, got {v!r}") from None
    if n < lo:
        raise FkbError(f"{flag} is at least {lo}, got {n}")
    return n


def game_line(ln):
    """Whether a script line reads or writes a game: ``diff``, ``apply`` and the live
    ``report_bom`` (``--stock live``)."""
    return ln.cmd in GAME_STEPS or (ln.cmd == "report_bom"
                                    and opts(ln.args, stock="none")["stock"] == "live")


#: the older word of a check a script may still say: it names the same check
_OLD_STOPS = {"unrouted": "no-route", "no_sink": "no-destination",
              "unfed": "no-feed", "underfed": "short-feed", "unconsumed": "no-taker",
              "unlimited": "no-limit", "low_stock": "short-stock", "locked": "needs-research",
              "no_robots": "no-robots", "off_ore": "no-ore", "off_water": "no-water",
              "on_terrain": "on-water-or-cliff", "mismatch": "foreign"}


def stop_code(word):
    """A ``stop_on`` word as the check code it names (case folded, old names mapped)."""
    w = str(word).strip().lower()
    return _OLD_STOPS.get(w, w)


def with_options(lines, extra):
    """``lines`` with ``extra`` (["STEP OPTS", ...]: ``fk build --with``) added to every line of
    each STEP, for this build only; options given later win (``opts``): one build's options
    without editing the script. -> the new lines."""
    add = {}
    for spec in extra or ():
        t = shlex.split(spec)
        if not t:
            continue
        cmd, args = t[0], t[1:]
        if cmd == "cover" and args:
            cmd, args = f"cover_{args[0]}", args[1:]
        if cmd not in STEPS:
            raise FkbError(f"--with {spec!r}: unknown step {t[0]!r}")
        add.setdefault(cmd, []).extend(args)
    missing = sorted(set(add) - {ln.cmd for ln in lines})
    if missing:
        raise FkbError(f"--with: the script has no {', '.join(missing)} step")
    return [Line(ln.n, ln.cmd, ln.args + add[ln.cmd], ln.text + "  " + " ".join(add[ln.cmd]),
                 ln.later) if ln.cmd in add else ln for ln in lines]


def at(names, spec):
    """The index of the step ``spec`` names: ``route``, or ``report_rates:2`` for the second
    report_rates of the script."""
    name, _, k = spec.partition(":")
    where = [i for i, n in enumerate(names) if n == name]
    try:
        k = int(k or 1)
        if k < 1:
            raise ValueError(k)
        return where[k - 1]
    except (ValueError, IndexError):
        raise FkbError(f"{spec!r} names no step of the script: a step is NAME, or NAME:K for its "
                       f"K-th time ({', '.join(names)})") from None
