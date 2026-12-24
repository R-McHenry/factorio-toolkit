"""What pollution costs: the biters it sends and what stopping them takes. No solver here.

Every running machine makes pollution. The ground and its trees take some of it up; what reaches a nest is spent there on
attackers, a fixed amount for each kind. So a factory pays for its pollution in mines and rounds, and the price of a thousand
units follows from three things: which biters come (the enemy's evolution, which time and pollution drive), what research has
added to the weapons, and how many of a crowd one mine reaches.

- A mine's blast takes ``MINE`` hit points from everything within 6 tiles. ``crowd(n)`` is how many attackers of a
  group of ``n`` it reaches. Measured: ``workbench/attacks/mines.py``, 156 fights of 10 to 200 biters against mines
  and nothing else.
- A round hits one attacker, and guns that hold waste next to none (``guns.jsonl``, 168 fights).
"""
from __future__ import annotations

import functools
import json
import math
import os

from fk.api import Misuse

MINES, ROUNDS = "land-mine", ("firearm-magazine", "piercing-rounds-magazine")
WEAPONS = (MINES, *ROUNDS)
TURRET = "gun-turret"           # what shoots the rounds
#: (evolution, turrets that fall for each attacker), straight between: a line of stone with a gun turret every 2 tiles and the research of
#: its stage, waves of 100 and 200 that it held (``combat/`` on the branch ``claude/combat``)
FALLEN = ((0.45, 0.0), (0.7, 0.03), (0.95, 0.15))
MINE = 250.0                    # hit points of one blast, before resistance and research
GROUP = 50                      # attackers that come together, where nothing says otherwise
GATHER = 4.0                    # minutes of attackers that come together: what reached the start of two maps (``cloud.jsonl``)
#: where the nests are: the pollution a minute that the ground and the trees before them take up when half of what could
#: reach them does. ``far``: the map of the toolkit's kickoff, its first nests 300 tiles off; ``near``: nests 200 tiles off, as
#: five other maps had them
NESTS = {"far": 10_000.0, "near": 1_500.0, "none": None}
#: the share of all pollution that nests would take up with no ground in the way: so much more a minute, once the cloud is there
SPREAD, AWAY, MOST = 0.003, 10.0, 0.9


@functools.lru_cache(None)
def enemies() -> dict:
    """What the game says of units, nests, weapons and what pollutes (``enemies.json``)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "enemies.json"), encoding="utf-8") as f:
        return json.load(f)


def known_here(facts) -> bool:
    """The machines and the enemies are the game's own: a mod's are not measured."""
    return set(facts["mods"]) <= {"base", "core", "space-age", "quality", "elevated-rails", "recycler"}


def nests_of(said):
    """What the ground takes up (``NESTS``) of ``far``, ``near`` or a number; None for ``none``."""
    if said is None or isinstance(said, str) and said in NESTS:
        return NESTS[said or "none"]
    try:
        soak = float(said)
    except (TypeError, ValueError):
        soak = -1.0
    if not 0 <= soak < math.inf:
        raise Misuse("nests are far, near, none, or the pollution a minute that the ground before them takes up when half "
                     f"of the rest reaches them ({NESTS['far']:g} is far, {NESTS['near']:g} near); got {said}")
    return soak


def reaching(seconds, made, soak=NESTS["far"]) -> float:
    """The share of what is made now that nests take up, so long after the start and with so much made since. Measured with a
    steady source on three maps, 1,000 to 30,000 a minute for two and a half hours (``workbench/attacks/cloud.py``)."""
    minutes = seconds / 60
    if minutes <= AWAY or made <= 0:
        return 0.0
    mean = made / minutes
    return min(MOST, SPREAD * (minutes - AWAY)) * mean / (mean + soak)


def party(attackers_a_minute) -> float:
    """How many come together: what gathers in ``GATHER`` minutes, 200 at the most in the game."""
    return min(200.0, max(10.0, GATHER * attackers_a_minute))


def crowd(n) -> float:
    """How many attackers of a group of ``n`` one mine's blast reaches."""
    return max(1.0, 2.1 * max(1.0, n) ** 0.25)


def hurt(damage, resist) -> float:
    """What is left of a hit after a resistance: so much off, then a share; a hit under what is taken off still scratches."""
    off, share = resist
    left = damage - off if damage - off >= 1 else 1 / (off - damage + 2)
    return left * (1 - share)


@functools.lru_cache(4096)
def mix(evolution) -> tuple:
    """((unit, its share of those that come), ...): half from each kind of nest, by the nests' own tables."""
    out = {}
    for nest in ("biter-spawner", "spitter-spawner"):
        w = {}
        for u, points in enemies()["nests"][nest].items():
            if evolution < points[0][0]:
                continue
            w[u] = points[-1][1]
            for (a, x), (b, y) in zip(points, points[1:]):
                if a <= evolution <= b:
                    w[u] = x + (y - x) * (evolution - a) / (b - a)
                    break
        for u, v in w.items():
            out[u] = out.get(u, 0.0) + v / sum(w.values()) / 2
    return tuple((u, v) for u, v in sorted(out.items()) if v > 0)


def evolution(seconds, pollution) -> float:
    """The enemy's evolution after so long and so much pollution made, with no nest destroyed."""
    f = enemies()["evolution"]
    x = f["second"] * seconds + f["pollution"] * pollution
    return x / (1 + x)


def before(hours, evo) -> tuple:
    """(seconds, pollution made) up to the start, from the hours played and the evolution they brought."""
    if not (0 <= evo < 1 and 0 <= hours < math.inf):
        raise Misuse(f"evolution is from 0 to 1 and hours are 0 or more; got {evo:g} and {hours:g}")
    if evo and not hours:
        raise Misuse("say how many hours were played as well (hours: 6): how far its pollution has spread hangs on it")
    f = enemies()["evolution"]
    return hours * 3600, max(0.0, evo / (1 - evo) - f["second"] * hours * 3600) / f["pollution"]


def war(techs) -> dict:
    """What research has added to rounds, gun turrets and mines."""
    out = {"round": 0.0, "gun": 0.0, "mine": 0.0}
    for t in techs:
        for k, v in enemies()["research"].get(t, {}).items():
            out[k] += v
    return out


def attackers(evo) -> float:
    """Attackers a unit of pollution sends."""
    units = enemies()["units"]
    return 1 / sum(w * units[u]["pollution"] for u, w in mix(evo))


def mines(evo, techs=(), group=GROUP) -> float:
    """Mines an attacker costs."""
    units, blast = enemies()["units"], MINE * (1 + war(techs)["mine"])
    return sum(w * math.ceil(units[u]["hp"] / hurt(blast, units[u]["explosion"]) - 1e-9) for u, w in mix(evo)) / crowd(group)


def magazines(item, evo, techs=()) -> float:
    """Magazines of a kind an attacker costs, out of gun turrets."""
    units, w, r = enemies()["units"], war(techs), enemies()["rounds"][item]
    hit = r["damage"] * (1 + w["round"]) * (1 + w["gun"])
    return 1 / r["shots"] * sum(s * math.ceil(units[u]["hp"] / hurt(hit, units[u]["physical"]) - 1e-9) for u, s in mix(evo))


def fallen(evo) -> float:
    """Gun turrets that fall for each attacker they stop."""
    for (a, x), (b, y) in zip(FALLEN, FALLEN[1:]):
        if evo <= b:
            return x + (y - x) * max(0.0, evo - a) / (b - a)
    return FALLEN[-1][1]


def bill(item, evo, techs=(), group=GROUP) -> dict:
    """All that stopping a unit of pollution with a weapon uses up, ``laid``: things put down for it."""
    n = toll(item, evo, techs, group)
    if item == MINES:
        return {item: n, "laid": n}
    lost = attackers(evo) * fallen(evo)
    return {item: n, TURRET: lost, "laid": lost}


def toll(item, evo, techs=(), group=GROUP) -> float:
    """How many of a weapon a unit of pollution costs that nests have taken up."""
    return attackers(evo) * (mines(evo, techs, group) if item == MINES else magazines(item, evo, techs))


__all__ = ["MINES", "ROUNDS", "WEAPONS", "NESTS", "nests_of", "GROUP", "known_here", "reaching", "party", "toll", "bill", "TURRET", "before", "enemies", "crowd", "mix", "evolution", "attackers", "mines", "magazines", "war"]
