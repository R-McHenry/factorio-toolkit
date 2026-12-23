# The modules

One line each. **Finished** means: stands anywhere, ports and rates written, parameters where useful, measured on its own bench at the plan's sizes.

| module | file | what it is for | state |
|---|---|---|---|
| Bench | `opening.fk` | one maker on a side of a robot-fed chest, stopping at a stock | parameters yes; no ports by design (robots serve it); shown only inside F1 |
| PitPair | `opening.fk` | two burner drills over two furnaces, 30 plates a minute | parameters yes; shown only inside F1 |
| **Shelf**<ore, plate, n> | `modules/shelf.fk` | a field smelts where it lies: n drills into n stone furnaces on one belt, coal in west, plates out east | **finished** at n = 5 and 10: 94 and 188 plates a minute measured (93.75 and 187.5 worked out), at 37,-143 and -103,-61. Test: `modules/tests/shelf.fk`, `lab/modcheck.py`, `lab/modbench.sh`. Copper goes by the same recipe time; not benched |
| Tap<item, limit> | `modules/store.fk` | a belt passes; a hand takes from it into the robots' stock, to a limit | ports yes, stacks; in F2; **no bench of its own yet** |
| FromStock<item, per_s, count> | `modules/store.fk` | a robot-filled chest onto a belt, one item | port yes; in F2 and Shelf's coal; **no bench of its own yet** |
| Reader, Board, Inside, Outside | `loop.fk` | the pieces round a mixed ring | parameters and signal ports yes; no belt ports; shown only inside F3 |
| Mall | `make_mall.py` | the ring as a whole | **not a module yet:** its table is adjustable, its place is not |

One module is finished. F2 is drawn from Shelf, Tap and FromStock joined by nets; its replay and new measurement are running.
Next: benches for Tap and FromStock, then Mall as a module with its own bench, and only then F4 (`shelf2.fk` keeps its ground).
