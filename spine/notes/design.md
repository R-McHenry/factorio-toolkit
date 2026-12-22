# The site and its conventions

One district = one `NAME.fk` + one `make_NAME.py` -> `out/NAME.fkp`; `make_all.py` holds the order they are
pasted in, and every district is compiled around the ones before it. All cells are map cells; every paste is `@0,0`.

## Ore side (north and west of the smelters)
- Ore trunk, rows 34-39, running east: 34 Cu2, 35 Cu1, 36 Fe1, 37 Fe2, 38 Fe3, 39 Fe4. Copper takes the north rows
  and turns off furthest east, so no drop crosses a standing row. Rows 28-33 are free for the far patches' trunks.
- Pole trunk along y=40. Coal row y=41 passes over the head of every smelter column; stone runs along row 33.
- Patches: iron W (-38..-2, 65..89) rows of drills up x 0, 1, 2; copper W down x -32; coal up x 56; stone down x 66.

## Smelter columns (11 wide, head y 41-47, furnaces y 48-95, plate out at (x0+5, 96))
- iron x0 = 100, 82, 70, 58 (Fe1..Fe4); copper x0 = 112, 124 (Cu1, Cu2); brick x0 = 141 (half as long).
- Growth: a new column goes to the west (iron); a faster furnace is an upgrade in place.

## Spine (from y 97, open end south). `make_spine.py` holds the table and is the one place it is written.
- Lanes: iron 100-103 | copper 106-109 | circuits 112-113 | plastic 116 | steel 119 | coal 122 | stone 125 |
  brick 128 | red circuits 131 | blue circuits 134 | sulfur 137. Two free cells beside every group, so one
  underground pair passes a group. A lane starts where its maker's rib is.
- A tap is a staircase of splitters across the group with priority to the rib, then a straight row under
  everything; a load is the same backwards. A rib gives the row it wants; the line ends at x 93 (W) or x 140 (E).
- One item a lane where a tap takes it: two items on one belt block a rib that uses only one of them.
- Strips: W x 94-98 (poles 94, the science loop 96 south and 97 north, hands 95 and 98); E x 139 poles every 7
  rows from 98, so east lines keep off rows 161, 168, 175, 182, 189, 196, 203, 210, ...

## Ribs: slots of 24 rows. W x 45..92, E from x 141.
| slot | west | east |
|---|---|---|
| 97-139 | circuits (116-137) | steel x 139-152, oil x 153-202 (rows 98-160) |
| 140-163 | mall on a sushi loop | (oil, steel) |
| 164-187 | labs, on the loop of all packs | red circuits |
| 188-211 | red and green science | blue science |

An east rib's packs run west along one row to column 99, where a hand puts them on the loop beside a counting tile.
Rows of makers are `Twin` cells (twin.fk): two makers over and under one product belt, two feeds on each side.

## Roboports
F (-30,52), B (47,28), C (97,50), D (97,100), E (73,150) in the mall loop. When the west patches are complete F
moves to (147,150) for the east ribs. Further ones come from the mall after blue science.

## The starter (scaffolding, out when the mall runs)
Hubs of a requester chest and makers round the kit's roboport; the bank's 12 furnaces under the ore trunk feed
them by one belt. 50 logistic robots carry about one item each a trip, so what comes in bulk comes by belt.
