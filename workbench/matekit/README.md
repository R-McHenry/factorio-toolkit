# matekit: interfaces for kissing ports, and modules whose size is a parameter

A test bed beside the toolkit. Nothing here changes the toolkit; `fk/ground.patch` is a proposed fix for it.

## Interfaces (`mate.py`, `library.py`)

An `Interface` is a named row of belts across an edge: which way each flows and what is on each of its lanes.
A module declares an edge as the plug or the socket of an interface and is checked once, alone, by following its items
from edge to edge. After that any plug mates with any socket of that interface. A two-way road is its own mate.
Ports that are not joined stay open and are listed.

| Interface | Lanes | Modules |
|---|---|---|
| `bus4` | four belts: iron, copper, steel, green circuits | straight, right, left, split, merge |
| `science` | red and green on one belt, blue and black on the next | the same five, from the same code |
| `sushi` | two belts, opposite ways, mixed | road, turn, dead end, three- and four-way junction |
| railway | `single` or `double` track (in `railkit`) | straight, bend (`railfam.py`) |

## Sizes as parameters (`param.py`)

A `Family` is a module with sizes left open and a procedure that builds it. Its ports keep their interface at every
size, and the far port moves in a straight line with each size. So `fit(a, b)` gives the sizes that close a gap exactly,
or says why none does, without building anything. `prove` checks both promises by building many sizes.
The same solver serves belts (`beltfam.py`), rails (`railfam.py`) and `.fk` modules (`fkfam.py`).

## What the toolkit has already

A `.fk` box, shape and port may be written as formulas of a parameter. That works in 0.4.0 but for one fault: a module
that holds only belts is treated as solid ground, so nothing can be laid in it. `fk/ground.patch` fixes that. The cases in
`fk/` need it (`fkfam.py` alone does not).

## Checks

`t_shape.py`, `t_param.py`, `t_fkfam.py` and `t_rail.py` need no game. `t_game.py`, `t_sushi.py` and `t_rail.py --game` need
`FK_FACTORIO` (2.1.28), `PYTHONPATH` set to the toolkit, `railkit` in the folder beside this one, and
`python -m fk sim start --kickoff --folder gamefolder`.

## Limits

- `join` closes a gap with one module. It does not look for obstacles or chain modules; that is a router's job.
- Yellow belts only. The sushi road is shown to keep moving with nothing taken off; consumers are not tested.
- The number of belts is fixed by the interface, not a size.
- In `.fk` there is no `interface` word and no `mate` yet.
