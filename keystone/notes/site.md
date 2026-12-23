# The ground, and the conventions both halves share

Read from a survey copy of the start map (bench `survey`, 40 by 40 chunks generated). `ground-home.txt` holds
-160,-240..240,320 and `ground-east.txt` 240,-240..640,320. x grows east, y grows south. Every paste is at `@0,0`.

## What lies where (box, amount)
| | near, an opening only | lasting |
|---|---|---|
| iron | -37,65,-2,89: 279k; -157,72,-141,86: 364k | 275,-67,306,-40: 2.0M; 460,-224,503,-188: 5.2M; 522,-96,565,-42: 10.8M |
| copper | -57,19,-34,44: 189k | 17,-219,31,-204: 431k; 521,-164,557,-122: 3.1M |
| coal | 34,40,60,64: 345k | 375,-165,408,-130: 4.9M |
| stone | 57,-22,75,-4: 260k | 377,315,402,340: 2.1M |
| oil | three wells at 6..16,-9: 300 % each | 168,234,192,244: seven wells, 2.9M |
| uranium | - | 418,96,446,120: 1.9M |

Water: the lake at -54..-20,-84..-30. Nests at the start that matter to the plan: 87,-299 and 87,-250; 223,-263;
484,-41 (it sits on the way to the big iron); 475,-257; 381,-486; -238,-150; -355,-15; -475,75. They spread, so look again.

## What the research asks of the ground
All packs to the edge take about 1.35M iron ore and 0.99M copper ore, before rockets, buildings and ammunition
(`lab/packbill.py`). The near copper holds a fifth of its share and the near iron about half. So the far iron and the far copper are
not an extension but part of the plan, and the bus must be loaded from the east as well as from the west.

## Conventions
- **The bus runs south.** Its head is at y 100, x 100..139, and its south end stays open. Ore arrives from both sides along rows
  north of it, smelters stand between those rows and the head. (The corridor is Spine's; the ground west of x 60 below y 60 is forest,
  and the corridor x 96..160, y -60..160 is nearly bare.)
- **Lanes, west to east, two free cells between groups:** iron 100-103, copper 106-109, circuits 112-113, plastic 116, steel 119,
  coal 122, stone 125, brick 128, red circuits 131, blue circuits 134, sulfur 137.
- **Ribs** stand west (x 45..92) and east (x 142..204) in slots 24 rows high from y 100. A rib takes its inputs at the end that meets the bus.
- **Bulk rides belts of its own.** Science, the mall and ammunition ride mixed belts with a limit on each item where it gets on.
- **Science is sized to 30 of each pack a minute.** See the sizing below.
- **A belt that ends a layer ends facing the way the next layer runs.** The bus lanes run south, so both trunks end facing south.
- **Power:** the kit's reactor at the lake, then its other half, then the lasting plant by the uranium.

## Science sized
86 technologies, 29 by trigger, 1,127,275 lab-seconds: the brief's numbers hold (`lab/techs.py`).
At 30 a minute the 21,805 units take 12.1 h, spread over the planets' work, which takes about as long. Nearly all are 60 s units, so
30 a minute keeps 30 plain labs busy, or 20 at +50 % speed.
At full flow Nauvis makes red, green, blue, purple and yellow: 53 iron ore/s and 40 copper ore/s with plain machines and no modules.
