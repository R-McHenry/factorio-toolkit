# The modules

One line each. **Finished** means: stands anywhere, ports and rates written, parameters where useful, measured on its own bench at the plan's sizes.

| module | file | what it is for | state |
|---|---|---|---|
| Bench | `opening.fk` | one maker on a side of a robot-fed chest, stopping at a stock | parameters yes; no ports by design (robots serve it); shown only inside F1 |
| PitPair | `opening.fk` | two burner drills over two furnaces, 30 plates a minute | parameters yes; shown only inside F1 |
| **Shelf**<ore, plate, n> | `modules/shelf.fk` | a field smelts where it lies: n drills into n stone furnaces on one belt, coal in west, plates out east | **finished** at n = 5 and 10: 94 and 188 plates a minute measured (93.75 and 187.5 worked out), at 37,-143 and -103,-61. Test: `modules/tests/shelf.fk`, `lab/modcheck.py`, `lab/modbench.sh`. Copper goes by the same recipe time; not benched |
| **Tap**<item, limit> | `modules/store.fk` | a belt passes; a hand takes from it into the robots' stock, to a limit | **finished**: with a limit of 100 it rested at 122 and then held the stock at 98 to 100. Test: `modules/tests/store.fk` |
| FromStock<item, per_s, count> | `modules/store.fk` | a robot-filled chest onto a belt, one item | works in the same test; its top rate (0.83 a second, one hand) not measured by itself |
| **FirstMall** | `modules/mall.fk`, written by `modules/make_malls.py` | basic building goods from iron and copper plates, each to a limit; the products are a table | **finished**: alone on bare ground at -103,-61 every limit was met by 50 minutes, labs last; and in the chain from the kit. Its iron hands were its brake (150 plates a minute); now fast ones, that version is being measured |
| RedGreen<m> | `modules/redgreen.fk` | red and green packs from iron and copper plates, asked for 30 of each a minute | compiles complete; its bench (`lab/rgbench.sh`) is playing |
| Reader, Board, Inside, Outside | `modules/loop.fk` | the pieces a mall is written from | parts of FirstMall, not used alone |
| Bench, PitPair | `opening.fk` | the opening's robot-fed makers and burner pits | scaffolding of F1; shown only there |

F1 is one-off scaffolding round the kit. F2 and F3 are now drawn from modules joined by nets.
Next: F4's second shelves (`shelf2.fk`), then red and green science as modules.
