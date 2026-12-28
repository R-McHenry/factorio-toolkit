# Where each piece stood when the work was paused (2026-12-28)

All helpers and all games are stopped. The commit that adds this file also holds the helpers' unfinished files as they lay; the last state that was checked is 2bcaec9. The order given to each helper is repeated in short, so that a new one can take it up.

| piece | last thing proven | unfinished in the files | next |
|---|---|---|---|
| Opening (`opening/east/`, unfinished `opening/east2/`) | rocketry 88, nests gone by 100, no loss; the east gave 0 | a second, belt-fed row of benches by minute 45-50 | the arm's goods ready at 95; more drills at home so that it holds 800; then the arm itself (the spider's stop is mended); 2,000 plates a minute from 105-115; one play to 150 |
| Gleba (`blocks/gleb_chain.fk`, `fields/gleb_farm.fk`) | farm and chain, nine hours of mine; 100 minutes lost after 40 without power | **`gleb_chain` is changed in the middle of the mending: take 2bcaec9 for the proven one**; `gleb_yard` begun | find what the chain waits for after a power cut, back within 20-30 minutes; then power, rocket fuel, yard, rounds; eight hours joined with a late ship; the spidertron goes round by itself |
| Aquilo (`blocks/aqui_*`) | five blocks on the bench (helper); none checked by me | three chests of solid fuel a tower, a fourth exchanger with two turbines; an ice melter froze for want of a heat pipe beside it | a fourth pack plant; the join on the real ground, five hours with cuts; then built by robots in two calls, each load whole by stage |
| Edge ship (`blocks/edge_ship.fk`) | gets there at 30 km/s (helper), at 39 without a spare railgun (mine) | railguns that last, rounds made on deck; no report yet | five trips Nauvis-Gleba-Aquilo with the same ship, then the edge |
| Biolabs and nest (`blocks/biolabs.fk`, `blocks/nest.fk`) | nothing yet | both begun; no report yet | nest first, then biolabs for eleven kinds of pack |
| Foundries at home (`blocks/foundry_home.fk`) | the block on the bench (helper) | scarce calcite shared by two blocks | which rows to change for 124 calcite a minute; calcite in ship loads; the change of a running row of the eastern iron |
| Fulgora start (`bench/fulg_start*`) | whole base in 2 h 36 with all goods overhead (helper, twice) | - | my replay with a third of the goods at 0, 55 and 105 minutes: first pack at 175, thirty a minute touched at 179, nothing stuck, the last pieces still missing at 212. So a ship is loaded by stage |
| Vulcanus | the yard built by robots, 19 rockets an hour (mine) | - | nothing |

After these: purple and yellow packs at home, then how the pieces join in time.

## Fulgora, two improvements to draw (asked for after the pause)

- **Two goods on a belt.** The sorter's thirteen goods each run on a belt of their own with only the north lane fed (`blocks/fulg_scrap.fk`, rows 35 to 63). Paired, one good a lane, they are seven belts; a lane carries what it carried before (15 a second), so nothing is lost. Pair goods that go to the same user, so that a belt need not be parted again. Each good keeps its own overflow splitter, or a full one would stop its partner. The second good has to come in from the south side. Then the nets of `fields/fulg_base.fk` behind it.
- **Productivity modules in the scrap drills.** Four slots each. By sums, not tried: level 1 gives 16 % more scrap out of the same ground at 7 % less scrap a minute; level 3 gives 40 % at 44 % less. Level 1 in twelve working drills is 48 modules and wants a thirteenth drill; the red and green circuits for them come out of the scrap. The strips stand reserves already.
