# hourglass wall

From `tools/hourglass.py` (the many-to-many router's bench, DESIGN-M2M.md "The main test
case"), case `wall` of `CASES`: 12 producers down x=0, 12 consumers down x=20, 2
tiles apart, one net `plates` (iron-plate) from every producer to every consumer. Every position
is the bench's moved by its margin (8, 8), so the bench's routing box starts at
(0, 0): a `.fkp` frame has no negative tiles.

## Asks

Straight from `hourglass.spec("wall")` and `hourglass.source()`: each producer is a requester
chest at its listed rate, each consumer a provider chest at `round(total / consumers, 4)`.

- producers: 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
- total: 12/s
- each consumer: 12 / 12 = 1/s

The rates are written in `design.fk` (`rate=` on every chest), so the language carries every
figure (A5 holds for chests). The net's reach mode is the default (`reach`: every producer's
items reach every consumer).

## The wall

The bench's `blocked` tiles, written as a keep-out: three tiles thick (x 17..19) across the whole routing box, one free tile at y 19. `box:17,0,20,19 + box:17,20,20,40`. It is ground the router may not use; nothing stands there in a game, so the oracle measures the layout without it.

## Route settings (`build.json`)

The bench's routing box: `bounds` [0, 0, 37, 40] (the two columns and a 8-tile margin). The
effort is not the entry's: `corpus.py route` runs the rounds of `corpus/ROUNDS.json` (SPEC C6)
and the entry passes at the first round that meets its asks. The bench's own setting (`m2m` on
main, the width rung on the branch) is round 2 on main and round 3 on the branch.

## Layout

`layout.meta.json` says which toolkit laid `layout.fkp`, and with what. The written layout has
medium poles from the toolkit's power cover (`cover.cover_power`): the oracle powers the
inserters through them. It was laid for a force with no research (hands 1 and 1, no belt
stacking), the route step's default and the oracle's default force. See the corpus notes
(`docs/notes-corpus.md`) for the judged figures on main and on the router branch.

The producers' rates are written in the source (`"stated": true` in `asks.json`): the oracle
meters each at its rate.
