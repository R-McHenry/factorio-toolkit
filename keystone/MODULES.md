# The modules

One line each. **Finished** means: stands anywhere, ports and rates written, parameters where useful, measured on its own bench at the plan's sizes.

| module | file | what it is for | state |
|---|---|---|---|
| Bench | `opening.fk` | one maker on a side of a robot-fed chest, stopping at a stock | parameters yes; no ports by design (robots serve it); shown only inside F1 |
| PitPair | `opening.fk` | two burner drills over two furnaces, 30 plates a minute | parameters yes; shown only inside F1 |
| **Shelf**<ore, plate, n> | `modules/shelf.fk` | a field smelts where it lies: n drills into n stone furnaces on one belt, coal in west, plates out east | **finished** at n = 5 and 10: 94 and 188 plates a minute measured (93.75 and 187.5 worked out), at 37,-143 and -103,-61. Test: `modules/tests/shelf.fk`, `lab/modcheck.py`, `lab/modbench.sh`. Copper goes by the same recipe time; not benched |
| Tap | `shelf.fk` | plates off a belt into the robots' stock, to a limit | parameters yes; no port to the belt |
| Reader, Board, Inside, Outside | `loop.fk` | the pieces round a mixed ring | parameters and signal ports yes; no belt ports; shown only inside F3 |
| Mall | `make_mall.py` | the ring as a whole | **not a module yet:** its table is adjustable, its place is not |

One module is finished. F1 and F2 work and are measured as layers, but F2 still uses the first shelves, drawn at fixed cells (`shelf.fk` beside the plan).
Next: F2 rebuilt from Shelf, with nets for its coal and its trunks; then Mall as a module with its own bench; and only then F4.
