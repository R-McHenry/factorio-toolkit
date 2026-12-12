"""build-ladder.py: a build that climbs the ladder by itself (TOOLKIT.md, "The ladder: throughput
options and the feedback that names each"). It routes once, then rounds of hands, tier and judge:
each round reads the judge's grade of every net in code, and for the nets ``limited-by-setting``
raises the option that binds one rung, then judges again. It stops when no net is limited by
setting, or when every option that binds is at its top rung.

The two options it climbs are the ``hands`` step's ``allow`` list (inserter, then fast, then
bulk) and the ``tier`` step's ``allow`` list (yellow, red, blue, turbo). It starts each at the
lowest rung, its own choice (``hands(d, allow=["inserter"])``, ``tier(d, allow=["yellow"])``), and
passes both lists on every call. The judge names the one that binds on each net: a net is
``limited-by-setting`` with ``tier(allow=[...])`` in its ``why`` where one of its lanes is full,
with ``hands(allow=[...])`` where one of its hands is.

Both lists are the whole build's: there is no per-net ``allow``. A rung added to a list is
offered to every net, and ``minimize`` gives it only to the connectors whose need the lower rungs
do not meet, so a net that is not short keeps its yellow belts and plain hands. A per-net hand
kind or count is a route setting (``settings NET: fast-inserter only``, ``count 2``); that one
re-routes the net, so this script leaves it to the source. Climbing per net would need an
``allow`` list per net on the hands and tier steps (or a net setting they read).

Without ``out/avail.json`` the hands step keeps the kind of every hand the committed layout has
(its ``research:`` line says so), whatever ``allow`` says: a second build of the same folder
starts from the hands the first one laid, and climbs fewer rounds.

Copy it with an example into a game folder and run `fk build build-ladder.py`. The example it
was written on is belt-switch.fk, whose ore and plate belts start full at yellow and whose
furnace hands start full as plain inserters."""
import sys

from fkcore import hands as handsmod
from fkcore import tiers
from fkcore.build import *  # noqa: F403 - the steps

#: the rungs of each option, lowest first, and the step whose allow list climbs them
LADDER = {"hands": handsmod.HANDS, "tier": tiers.TIERS}
MAX_ROUNDS = 8


def limited(judged):
    """[(factory, JudgeNet)] of every net limited by setting."""
    return [(f, n) for f, j in judged.items() for n in j.nets.values()
            if n.cls == "limited-by-setting"]


def binds(nets, allow):
    """{option: nets it binds}: the options whose allow list a limited net's ``why`` names."""
    out = {}
    for opt, rungs in allow.items():
        word = f"{opt}(allow={list(rungs)!r})"
        n = sum(1 for _f, x in nets if word in x.why)
        if n:
            out[opt] = n
    return out


def run_round(d, allow):
    """hands, tier and judge under ``allow``. ``downgrade``: each round lays the lowest rung of
    the list that meets the need, whatever the last build (or round) laid, so the same design
    climbs the same way every build. -> the judged draft."""
    d = hands(d, "minimize", allow=list(allow["hands"]), downgrade=True)
    d = tier(d, "minimize", allow=list(allow["tier"]), downgrade=True)
    return judge(d)


def climb(d):
    """Rounds of hands, tier and judge, one rung up for each option that binds; each round
    starts from the routed draft ``d``. -> the last round's draft."""
    allow = {opt: rungs[:1] for opt, rungs in LADDER.items()}
    got = run_round(d, allow)
    nets = limited(got.judged)
    say(f"round 1: {_words(allow)}; {len(nets)} limited by setting")
    for k in range(2, MAX_ROUNDS + 1):
        if not nets:
            say("ladder: stopped, nothing limited by setting")
            break
        up = [opt for opt in binds(nets, allow) if len(allow[opt]) < len(LADDER[opt])]
        if not up:
            say(f"ladder: stopped, {len(nets)} limited by setting with every option that "
                "binds at its top rung")
            break
        for opt in up:
            allow[opt] = LADDER[opt][:len(allow[opt]) + 1]
        was = len(nets)
        got = run_round(d, allow)
        nets = limited(got.judged)
        say(f"round {k}: {_words(allow, up)}; {was} -> {len(nets)} limited by setting")
    else:
        say(f"ladder: stopped after {MAX_ROUNDS} rounds")
    for f, n in nets:
        say(f"still limited: {f} {n.net}: {n.why}")
    say(f"ladder: {got.verdict.line}")
    return got


def _words(allow, up=None):
    return "; ".join(f"{opt}(allow={list(allow[opt])!r})" for opt in (up or allow))


def build(game):
    d = read_surface(game, "nauvis",
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = stop_on(d, "no-destination", "cannot-carry")
    d = read_terrain(d, "none")
    d = run_models(d)
    d = elaborate(d)
    d = size(d)
    d = report_rates(d)
    d = asks(d)
    d = place(d)
    d = route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
              hand="any", ug="yellow")
    d = climb(d)
    d = report_rates(d)
    d = cover_robots(d, "logistic")
    d = cover_power(d, pole="any")
    d = floorplan(d)
    d = checks(d)
    return write_layout(d)


if __name__ == "__main__":
    build(sys.argv[1])
