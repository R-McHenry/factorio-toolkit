"""The command line (B7, B6, K17, S5, V1).

Every command is a function that returns data; this module parses the words, calls the one
function, and prints what it returned. Nothing is computed here.

    fk build [SCRIPT | SOURCE.fk] [--fresh] [--background] | fk build status|stop     B5, B6
    fk seeds LAYOUT NET                                                               S5
    fk picture LAYOUT [--box X0,Y0,X1,Y1] [--zoom N] [--terrain FILE] [--empty]       V1
    fk ratio ITEM RATE                                                                K24
    fk terrain read AREA -o FILE                                                      Z2
    fk read AREA | fk inspect AREA | fk walk AREA NET | fk census AREA | fk stock AREA   X1, X2
    fk compare LAYOUT [@X,Y[,R]]                                                      X7
    fk paste LAYOUT [@X,Y[,R]] | fk place NAME X,Y [DIR] | fk remove ... | fk decon ...   X10-X12, K17
    fk turn | recipe | request | wire | cut | upgrade | research | game LUA           X13, X14
    fk sim start|stop|play PLAN|save NAME|load NAME|saves|compare A B                 K6, K10-K12, K23
    fk oracle measure SOURCE LAYOUT | fk oracle lua SOURCE                            O2, O6
    fk corpus [NAME ...]                                                              C1
    fk check power|robots|beacons LAYOUT                                              Q11

The write commands act on the live game, or on the planner with ``--sim`` (K17).
"""
from __future__ import annotations

__all__ = ["main", "COMMANDS"]


def _print(result) -> int:
    """Print what a function returned (B7): its report lines, then its findings."""
    for line in getattr(result, "lines", ()) or ():
        print(line)
    if not getattr(result, "lines", None) and result is not None:
        print(result)
    return 0


def cmd_build(args) -> int:
    # STUB: fk.build.context.run_script / fk.build.background; a .fk argument or no script runs
    # fk/build/default_build.py (B5)
    raise NotImplementedError


def cmd_seeds(args) -> int:
    from .layout.text import load
    from .router.seeds import seed_lines
    for line in seed_lines(load(args[0]), args[1]):
        print(line)
    return 0


def cmd_picture(args) -> int:
    # STUB: parse --box --zoom --terrain --empty; fk.picture.picture
    raise NotImplementedError


def cmd_ratio(args) -> int:
    # STUB
    raise NotImplementedError


def cmd_terrain(args) -> int:
    # STUB
    raise NotImplementedError


def cmd_view(word, args) -> int:
    # STUB: fk.game.read.read then the view of fk.game.views named by word
    raise NotImplementedError


def cmd_compare(args) -> int:
    # STUB
    raise NotImplementedError


def cmd_write(word, args) -> int:
    """A write command: the same words as the plan action (K17)."""
    # STUB: fk.game.write.ACTIONS[word] on the live game, or the planner with --sim
    raise NotImplementedError


def cmd_sim(args) -> int:
    # STUB: fk.planner
    raise NotImplementedError


def cmd_oracle(args) -> int:
    # STUB
    raise NotImplementedError


def cmd_corpus(args) -> int:
    # STUB
    raise NotImplementedError


def cmd_check(args) -> int:
    # STUB
    raise NotImplementedError


_VIEWS = ("read", "inspect", "walk", "census", "stock")
_WRITES = ("paste", "place", "remove", "decon", "turn", "recipe", "request", "wire", "cut",
           "upgrade", "research", "game")

COMMANDS = {"build": cmd_build, "seeds": cmd_seeds, "picture": cmd_picture, "ratio": cmd_ratio,
            "terrain": cmd_terrain, "compare": cmd_compare, "sim": cmd_sim, "oracle": cmd_oracle,
            "corpus": cmd_corpus, "check": cmd_check}
COMMANDS.update({w: (lambda a, w=w: cmd_view(w, a)) for w in _VIEWS})
COMMANDS.update({w: (lambda a, w=w: cmd_write(w, a)) for w in _WRITES})


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = COMMANDS.get(argv[0])
    if cmd is None:
        print(f"fk: no command {argv[0]!r}; `fk help` lists them")
        return 2
    return cmd(argv[1:])
