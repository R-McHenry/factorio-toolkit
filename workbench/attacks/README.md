# What a factory's pollution costs it

Measured in the game (2.1.28) for the plan over time (`scripts/timeplan/attacks.py`). Three questions: how much of what a factory makes reaches a nest, who comes for it, and what
stopping them takes in mines and rounds.

## Where pollution goes

A steady source of 25 chunks round the start, for up to three hours, and the game's own books of who took it up (`cloud.py`, `cloud.jsonl`, printed by `books.py`). Attackers were counted and
taken away 110 tiles off. Map 0 is the toolkit's kickoff, its first nests 300 tiles from the start; the others have theirs at 200, as had all five other seeds tried (`nests.py`).

| Pollution a minute | Map | Nests take, 30 to 60 min | 60 to 90 | 90 to 120 | 120 to 150 | Evolution at 150 min |
|---|---|---|---|---|---|---|
| 1,000 | kickoff | 0.4% | 0.6% | 1.2% | 1.6% | 0.15 |
| 3,000 | kickoff | 2.5% | 3.5% | 4.8% | 6.3% | 0.31 |
| 10,000 | kickoff | 4.0% | 8.4% | 15.7% | 19.6% | 0.58 |
| 30,000 | kickoff | 8.6% | 17.5% | 25.2% | 32.8% | 0.80 |
| 1,000 | seed 2 / seed 4 | 6.2% / 5.6% | 9.2% / 9.0% | 9.6% / 11.8% | 10.2% / 14.7% | 0.15 |
| 10,000 | seed 2 | 6.6% | 13.8% | 21.3% | 27.9% | 0.58 |

- **The ground and the trees take most of it**, for hours. In the first half hour next to nothing comes.
- **The share grows with time, and with how much more is made than the ground on the way takes up.** The rule: 0.3% a minute from the tenth minute on, times rate / (rate + soak), where soak is
  10,000 a minute for the kickoff's map and 1,500 for the nearer nests. From 3,000 a minute on, or with near nests, it is within half of what was measured from the second half hour on, mostly within a quarter. At 1,000 a
  minute on the kickoff's map it says twice too much of next to nothing.
- **An attacker costs its nest what the game's table says:** 4 to 5 pollution each while only small biters come (4 in the table), 36 at evolution 0.8 (42).
- **Evolution** is the game's formula to the second decimal: 0.9 for each million of pollution and 0.0144 an hour, x / (1 + x) of the sum.
- **They come together:** about four minutes' worth of attackers at a time, seen from the attacker's side.

## What stops them

Mines and nothing else, in deep fields; then guns behind stone, and nothing else (`mines.py`, on the bench of the combat study, branch `claude/combat`). `fit.py` holds the rule against each fight.

- **One mine reaches 4 to 5 attackers of a group of 10 to 30, 7 of 100 and 8 of 200**, whatever they are and however thick the field is: 2.1 times the fourth root of the group. A mine takes 250
  hit points from each, so a small or a medium biter dies of one, a big one of two, a behemoth biter of 15. Of 52 settings the rule is within a fifth of 43, and within 0.71 to 1.34 of all.
- **Guns waste next to nothing.** Rounds shot are hit points over what one shot does after resistance, middle 1.00, 0.64 to 1.16 over 39 settings.

What a thousand units of pollution **that nests have taken up** cost with no research, in groups of 50:

| Evolution | Attackers | Mines | Yellow magazines | Red magazines |
|---|---|---|---|---|
| 0 to 0.2 | 250 | 45 | 75 | 50 |
| 0.3 | 150 | 27 | 243 | 78 |
| 0.5 | 87 | 16 | 317 | 90 |
| 0.7 | 27 | 6 | 1,776 | 711 |
| 0.9 | 22 | 5 | 1,794 | 723 |

The later the enemy, the more pollution one attacker costs it, so mines get cheaper with time while rounds without research get dearer: two dozen times as many yellow magazines from the start to the end. By then
a factory that has only yellow rounds pollutes more by making them than they answer for.

## Mines alone as a wall, and against nests

The brief that came of it is `docs/LANDMINES.md`. `strips.py` prints which depths of field held one wave (`strips.jsonl`), `again.py` sends ten waves with robots putting mines back (`again.jsonl`, on the siege of the combat study),
`buildings.py` lays mines against nests and worms.

## What is not in it

Turrets and walls themselves, repairs, what falls, and nests that are cleared or that spread. Pollution comes from the start, not from mines far out that may lie nearer to nests. Fire and lasers, which `combat/README.md` finds cheap, are
not yet choices of the plan.
