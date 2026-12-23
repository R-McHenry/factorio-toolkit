# The modules

One line each. **Finished** means: stands anywhere, ports and rates written, parameters where useful, measured on its own bench at the plan's sizes.

| module | file | what it is for | state |
|---|---|---|---|
| Bench | `opening.fk` | one maker on a side of a robot-fed chest, stopping at a stock | parameters yes; no ports by design (robots serve it); shown only inside F1 |
| PitPair | `opening.fk` | two burner drills over two furnaces, 30 plates a minute | parameters yes; shown only inside F1 |
| Place | `shelf.fk` | one drill, one furnace, two hands: 18.75 plates a minute | parameters yes; **no ports, and its belt is drawn apart from it at fixed cells** |
| Shelf | - | a whole row of Places with its belt, coal in and plates out | **missing.** Two rows are drawn by script at map cells. To be one module, length as a parameter, before the second rows are built |
| Tap | `shelf.fk` | plates off a belt into the robots' stock, to a limit | parameters yes; no port to the belt |
| Reader, Board, Inside, Outside | `loop.fk` | the pieces round a mixed ring | parameters and signal ports yes; no belt ports; shown only inside F3 |
| Mall | `make_mall.py` | the ring as a whole | **not a module yet:** its table is adjustable, its place is not |

So nothing here is finished by this standard yet. F1 and F2 work and are measured as layers, in one spot.
Next: Shelf, then Mall, each with a bench of its own, and only then F4.
