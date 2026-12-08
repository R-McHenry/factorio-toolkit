# hourglass 24to24

From `tools/hourglass.py` (the many-to-many router's bench, DESIGN-M2M.md "The main test
case"), case `24to24` of `BIG`: 24 producers down x=0, 24 consumers down x=20, 2
tiles apart, one net `plates` (iron-plate) from every producer to every consumer. Every position
is the bench's moved by its margin (8, 8), so the bench's routing box starts at
(0, 0): a `.fkp` frame has no negative tiles.

## Asks

Straight from `hourglass.spec("24to24")` and `hourglass.source()`: each producer is a requester
chest at its listed rate, each consumer a provider chest at `round(total / consumers, 4)`.

- producers: 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2
- total: 48/s
- each consumer: 48 / 24 = 2/s

The rates are written in `design.fk` (`rate=` on every chest), so the language carries every
figure (A5 holds for chests). The net's reach mode is the default (`reach`: every producer's
items reach every consumer).

## Lowered asks (Rory 12-08)

The lab tests were too strict: c0 1.63/s ask what the oracle measured on round 3 (main `bae73eb`), not the bench's 2/s; the other consumers keep it. The layout is that round's (`layout.meta.json`).

## Route settings (`build.json`)

The bench's routing box: `bounds` [0, 0, 37, 64] (the two columns and a 8-tile margin). The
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
