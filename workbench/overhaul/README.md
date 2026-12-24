# Factory search in Bob's + Angel's

The factory search from `../modroute`, taken to Bob's and Angel's mods on Factorio 2.1.28. It is given a product and a
rate, and arranges modules and roads until everything comes from raw things at the west edge. The toolkit then lays the
belts and pipes and judges the result; the game counts what it makes. Picture: `factories.png`.

## Results (counted in the modded game)

| factory | modules / machines | search | compile | asked | made, once full | machines never used |
|---|---|---|---|---|---|---|
| red science (`out/red`) | 9 / 10 | 1st try, 845 places, 0.1 s | 8 s | 12/min | 12.0/min | 0 |
| green science (`out/g2`) | 34 / 39 | 1st try, 26,170 places, 1.7 s | 29 s | 12/min | 15.0/min | 0 |
| green without `angels-ore3` (`out/r3`) | 40 / 51 | 3rd arrangement, 2nd compile | 49 s | 12/min | 15.0/min | 0 |

- 15 where 12 was asked: machine counts are rounded up to whole ones.
- Green takes a long time to fill: 7.9/min in minutes 6 to 16, 13 to 15 from there on. `out/r3` needed about
  45 minutes of game time to reach 15, and three of its furnaces had not yet run after 35.
- Recipe by recipe (`against.py`) the work settles at the planned pace. In `out/g2` tin got there after about 75 minutes; iron
  still ran 19% above, and `stock.py` shows it going onto a belt that is filling (+20 plates a minute), not leaking.
  Lead runs in batches, so a short window shows it high or at nothing.

**Supplied free:** the raw things (`RAW` in `plan.py`: Angel's ores, wood, coal, water), power, and an endless place for
by-products at the east edge. When the by-product chests filled up, `out/r3` stopped altogether; the test empties them now.
Gases led out are not counted.

## Files

- `book.py`, `plan.py`: recipes on their machines, their costs, what a rate needs down to raw.
- `author.py`, `green_lib.py`, `rivals_lib.py`, `roomy.py`, `redo.py`: write one-recipe modules by trying shapes.
- `bake.py`: freezes a module's inside, so a large design only has the roads between modules to lay. `hands.py`: finds
  belt-to-belt hands, which the router cannot judge once frozen; the author refuses them.
- `search.py`: the search. `emit.py`: writes the design. `macro.py`: the search's own bigger modules. `fractal.py`: compares.
- `green.py LIBS W H TRIES TAG [ITEM RATE] [-dry] [-alone] [-no=ITEM]`; `red.py`.
- `t_game.py MINUTES FILL name`: the game test. `more.py`: goes on with what stands. `against.py`: work against plan. `stock.py`: are the belts still filling?
- `fk/`: the toolkit, branch `claude/overhaul`, commit 54f535dc, not pushed. `seatry/`: the one try at Seablock.

Start with `. ./env.sh`; the modded game: `python3.12 -m fk sim start --folder gamefolder` (see `gamefolder`).

## Recipe choice

With 54 modules for rival recipes added (84 in all) the search keeps the same recipes for green. Without `angels-ore3` it
sorts copper out of `angels-ore1`, then ingot, molten copper, cast plate: four recipes it had not used. Without `angels-ore6`
or `angels-ore5` it found nothing in 45 s.

## Its own modules, reused (`macro.py`, `fractal.py`)

From raw, each complete at the first arrangement: transport belt (10 things, 10 s), inserter (9, 3 s), electronic circuit (22,
16 s). For solder the search finds one, but no compile finished in the time given. Green science one level up, same rate:

| parts | field | pieces placed | places looked at | search | whole factory |
|---|---|---|---|---|---|
| one-recipe modules | 120x95 | 33 | 29,821 | 1st try, 5.0 s | complete |
| own belt + inserter, the rest one-recipe | 120x95 | 26 | 144,225 | 2nd try, 22.3 s | one pipe short |
| one-recipe modules | 130x125 | 33 | 235,598 | 6th try, 17.7 s | not compiled |
| all three own modules | 130x125 | 4 | 33,546 | 1st try, 2.9 s | one gas outlet short |

So its own modules make the search shorter only when they cover nearly everything, they take more machines (52 against 38, since
nothing is shared between them), and no factory made with them has compiled complete here yet.

## Seablock

One try, with a local copy that says 2.1. Its settings and first data stage load; it stops in `data-updates/coal.lua` line 26,
at `bob-carbon`, an item the current Bob's and Angel's do not have under that name. `seatry/log.txt` has more names it misses.

## What it cannot do yet

In order of weight:

1. Compile big frozen pieces reliably: the router lays a pipe beside a frozen pipe of another fluid, and the judge refuses.
2. Use by-products well: a later need can take from one, but nothing is planned round them; most leave at the edge.
3. Choose recipes by the whole picture: it goes by a cost worked out beforehand, not by what is already being made.
4. Close loops: recipes that need their own product (catalysts, most of Angel's better chains) are left out.
5. Rates above one module's: a goal is one module's worth.
