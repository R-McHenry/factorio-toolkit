# The site and its conventions

One district = one `NAME.fk` + one `make_NAME.py` -> `out/NAME.fkp`; `make_all.py` holds the order they are
pasted in, and every district is compiled around the ones before it. All cells are map cells; every paste is `@0,0`.

## Ore side (north and west of the smelters)
- Ore trunk, rows 34-39, running east: 34 Cu2, 35 Cu1, 36 Fe1, 37 Fe2, 38 Fe3, 39 Fe4. Copper takes the north rows
  and turns off furthest east, so no drop crosses a standing row. Rows 28-33 are free for the far patches' trunks.
- Pole trunk along y=40 (x 54..136, every 8). Coal row y=41 passes over the head of every smelter column.
- Patches: iron W (-38..-2, 65..89) rows of drills up x 0, 1, 2; copper W down x -32; coal up x 56; stone down
  x 66 then east along row 33.

## Smelter columns (11 wide, head y 41-47, furnaces y 48-95, plate out at (x0+5, 96))
- iron x0 = 100, 82, 70, 58 (Fe1..Fe4); copper x0 = 112, 124 (Cu1, Cu2), 142+ later; brick x0 = 141.
- Growth: a new column goes to the west (iron) or east (copper); a faster furnace is an upgrade in place.

## Spine (from y 97, open end south)
- Lanes: iron 100-103 | copper 106-109 | circuits 112-113 | steel 116, plastic 117 | coal 120, stone 121 |
  brick 124, red circuit 125 | blue circuit 128, sulfur 129 | pipes 132, 133. Two free cells between groups, so
  one underground pair passes a group.
- A tap is a staircase of splitters across the group with priority to the rib, then a straight row under
  everything; a load is the same backwards. The table is `make_spine.py`.
- Strips: W x 94-98 (poles x 94, science loop 96-97); E x 134-140 (coal 136, stone 137, brick 138, poles 139).
- Slots of 24 rows: 116, 140, 164, 188, 212, ... Ribs W x 45..92 (their lines end at x 93), E from x 141.

## Ribs
| slot | west | east |
|---|---|---|
| 116-139 | circuits | steel (98-155) |
| 140-163 | mall on a sushi loop | |
| 164-187 | labs, on the loop of all packs | |
| 188-211 | red and green science | |

## Roboports
F (-30,52), B (47,28), C (97,50), D (97,100), E (73,150) in the mall loop. Further ones come from the mall after
blue science.
