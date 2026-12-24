# modroute: a search whose steps are modules

A route search in which a step can be a road piece or a whole factory. It knows a module only by its box and its ports.

- `modroute.py`, `t1.py`: a four-belt bus through rocks, out of `Straight`, `Left` and `Right` of `examples/mating/bus.fk`, joined face to
  face. Two rock fields, 12 modules each, under a second of search; the toolkit judges both complete (not run in the game).
- `solve.py`: walks backwards from a product. A road piece moves the end of the walk; a factory module moves it and changes the item, and its
  other inputs become new walks. A walk ends at the west edge with a raw item.
- `author.py`, `lib.py`: write the small factory modules from recipes: try shapes from small to large, keep the first the toolkit compiles whole.
  Seven modules for red and green science in about 7 s.
- `macro.py`: the search packs its own answer into a new module (`macro0.json`, `macro1.json`). `level2.py`: the next level up.
- `emit.py`: a found factory as `.fk`; the toolkit lays the belts and poles. `t_game.py`, `t_game2.py`: build it in the game and count.

## Measured (Factorio 2.1.28, 6 minutes after 4 of filling)

| Factory | Asked a minute | Made a minute | Machines |
|---|---|---|---|
| red | 12 red | 12.0 | 3 |
| green | 15 green | 15.0 | 9 |
| both | 12 red, 15 green | 12.0, 15.0 | 12 |
| four times both, from its own two modules | 48 red, 60 green | 48.0, 60.0 | 48 |

Four times both from the small modules: no answer in 12 tries; the search shuts itself in. From its own modules: the first try, 47 s of search.

## What it does not do

- Plates arrive on as many separate belts as it likes at the west edge: nothing is split from one belt yet.
- One recipe for each product, one product for each module, no fluids, no by-products.
- It settles one input at a time and starts over when one is shut in. It does not look for the cheapest factory.
- Its own estimate of roads is not used by the router; the toolkit lays the belts afresh between the placed modules.
