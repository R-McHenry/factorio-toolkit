# Router baseline (`tools/corpus.py baseline`)

## 2026-12-11: the lane trace starts items at the design's rated in-ports

`lanes.traced` seeds an in-port that has a stated rate (`rate=` on the port line) with its
items; before, nothing downstream of the design's own inputs carried items in the trace, so
neither the judge's leak check (J1) nor the router's own lane check saw a mix there. `judge
all`: the 32 stored layouts are still complete. `route all`, rounds 1 to 5: 30 of 32 complete
at some round.

- `bay-purbay`: complete at round 3 (was no round). Before, its south chain's furnace feed
  and module feed met on one lane of the pack machines' belt and `out_b` measured 0/s in the
  oracle while the judge read the outer consumers as met. Fresh layouts in the oracle now:
  round 3 `out_a` and `out_b` 1.66 of 1.7855/s (the judge reads complete: a gap of 7%),
  rounds 4 and 5 met.
- `bay-yelbay`: complete at round 1 and met in the oracle, with low density structures on the
  left lane and processing units on the right of the chains' `lds | pu` belt. The round-1
  layout laid before the trace change carried low density structures on both lanes of that
  belt and processing units side-loaded onto one of them (55 connections with a foreign item
  under the new trace); the oracle admitted it because the rated supplies are metered at
  their asks, so the mixed lane never fills. The processing-unit feed arrives on both lanes
  of its port's belt, with no room for a stub beside the port; the pair side-loads that belt
  onto its own lane, and the router's port-lane check blames a feed only where its item goes
  on to a connection it is foreign at.
- `hourglass-32to16`, `hourglass-32to32`: no round, as before (64/s asked of one trunk; a
  turbo belt carries 60/s).

## 2026-12-11: in the oracle, an inserter onto a belt by the belt's speed

Factorio 2.1.27. `python tools/corpus.py admit all`: 32 of 32 stored layouts admitted.
`judge all`: 32 complete, no judge figure more than 5% from the oracle's. `route all`, rounds
1 to 5: 29 of 32 complete at some round, 30 with the outer consumers met. Complete at round 1:
12 (`bay-rfbay`, `bay-yelbay`, `chain-rfchain`, `chain-yelchain`, both balancers,
`smelter-stack`, five hourglasses); round 2: `bay-pmbay`, `chain-pmchain`, `mod-redmod`;
round 3: 12; round 5: `bay-ldsbay`, `hourglass-24to24`; no round: `bay-purbay`,
`hourglass-32to16`, `hourglass-32to32`.

## 2026-12-12: the full verdict, a two-lane consumer judged across both lanes

Main `bce4601c`. `python tools/corpus.py route all` (no oracle), rounds 1 to 5 of
`corpus/ROUNDS.json`. 29 of 32 designs are complete at some round; the outer consumers are met
at some round on 30. `-` is no round.

| Entry | Complete at round | Outer consumers met at round | Route s, all rounds |
|---|---|---|---|
| balancer-4x4 | 1 | 1 | 0.1 |
| balancer-4x4-rory | 1 | 1 | 0.0 |
| bay-blubay | 3 | 1 | 103.8 |
| bay-efbay | 3 | 1 | 33.9 |
| bay-grnbay | 3 | 1 | 17.6 |
| bay-ldsbay | 5 | 1 | 106.8 |
| bay-pmbay | 2 | 1 | 37.4 |
| bay-pubay | 3 | 1 | 80.3 |
| bay-purbay | - | 1 | 35.2 |
| bay-redbay | 3 | 1 | 12.0 |
| bay-rfbay | 1 | 1 | 21.4 |
| bay-yelbay | 1 | 1 | 2.9 |
| chain-bluchain | 3 | 1 | 58.0 |
| chain-grnchain | 3 | 1 | 9.8 |
| chain-pmchain | 2 | 1 | 30.2 |
| chain-puchain | 3 | 1 | 49.3 |
| chain-purchain | 3 | 1 | 10.3 |
| chain-redchain | 3 | 1 | 5.4 |
| chain-rfchain | 1 | 1 | 16.3 |
| chain-yelchain | 1 | 1 | 0.9 |
| hourglass-16to16 | 3 | 3 | 0.9 |
| hourglass-16to4 | 1 | 1 | 0.2 |
| hourglass-24to24 | 5 | 5 | 4.5 |
| hourglass-32to16 | - | - | 5.1 |
| hourglass-32to32 | - | - | 4.5 |
| hourglass-4to16 | 1 | 1 | 0.1 |
| hourglass-8to8 | 1 | 1 | 0.1 |
| hourglass-uneven | 1 | 1 | 0.1 |
| hourglass-wall | 1 | 1 | 0.1 |
| mod-engmod | 3 | 1 | 8.2 |
| mod-redmod | 2 | 1 | 14.5 |
| smelter-stack | 1 | 1 | 0.2 |

Not complete at any round: `bay-purbay` (four furnace nets of its second copy are short at
their drivers, 0.42 of 0.48/s and smaller; its stored layout judges complete),
`hourglass-32to16` and `hourglass-32to32` (64/s asked of one trunk; 52/s carried).

## 2026-12-11: the full verdict

Toolkit 5.2.1, router 5.2.1, main `14b1df1e`. `python tools/corpus.py route all` (no oracle):
each round is a whole build (route, hands, tier) graded by the build's one judge,
`steps.judge` against the design's ask table (`steps.asks`). A design passes at the first round
whose verdict is complete: every net connected, nothing leaking, every ask met, interior nets
included. The outer consumers' column is the reading the oracle measures: the round at which
every consumer end of `asks.json` is met. Rounds are those of `corpus/ROUNDS.json`, 1 to 5 (5:
everything at its best with turbo belts).

Passing, by round (first round complete): r1 10, r2 1, r3 5, r4 0, r5 2: 18 of 32. The outer
consumers are met at some round on 30 of 32.

The stored layouts (`corpus.py judge all`): 16 of 32 complete, all 32 with their outer consumers
met, no consumer end more than 5% from the oracle's record (C5).

| Entry | Complete at | Outer met at | Short nets (last round, asked / got items/s) | Cause |
|---|---|---|---|---|
| balancer-4x4 | r1 | r1 | | |
| balancer-4x4-rory | r1 | r1 | | |
| bay-blubay | none | r1 | c1/em/fe_ 19.50/16.76, c1/fe_ 19.50/17.00 (and c2's) | c-lanes (complete at r3 with it fixed) |
| bay-efbay | r3 | r1 | | |
| bay-grnbay | none | r1 | c1/fe 25.56/19.92 (and c2's) | c-lanes (r3) |
| bay-ldsbay | r5 | r1 | | rounds 1 to 4: lane (14 nets at 22.80/22.50) |
| bay-pmbay | none | r1 | c1/cu 12.98/11.75 (and c2's) | c-lanes (r2) |
| bay-pubay | none | r1 | c1/fe 30.35/28.02 (and c2's) | c-lanes (r3) |
| bay-purbay | none | r1 | c1/fe_ 31.29/27.34 (and c2's); h_electric_furnace_ 0.96/0.72; c2/p/0..3/x 0.48/0.42 to 0.11/0.06 | c-lanes, c-joint |
| bay-redbay | r3 | r1 | | |
| bay-rfbay | none | r1 | c1/cu 3.88/3.24, c1/fe 9.48/7.99 (and c2's) | c-lanes (r1) |
| bay-yelbay | r1 | r1 | | |
| chain-bluchain | none | r1 | em/fe_ 18.22/16.13, fe_ 18.22/16.36 | c-lanes (r3) |
| chain-grnchain | none | r1 | fe 25.57/19.92 | c-lanes (r3) |
| chain-pmchain | none | r1 | cu 12.89/11.71 | c-lanes (r2) |
| chain-puchain | none | r1 | cu 40.92/40.33, fe 30.35/28.02 | c-lanes (r3) |
| chain-purchain | none | r1 | fe_ 31.28/27.34 | c-lanes (r3) |
| chain-redchain | r3 | r1 | | |
| chain-rfchain | none | r1 | cu 3.79/3.19, fe 9.26/7.88 | c-lanes (r1) |
| chain-yelchain | r1 | r1 | | |
| hourglass-16to16 | r3 | r3 | | |
| hourglass-16to4 | r1 | r1 | | |
| hourglass-24to24 | r5 | r5 | | rounds 1 to 4: one belt, 47.63 on at most 45 (blue) |
| hourglass-32to16 | none | none | plates 64.00/52.00 | one belt |
| hourglass-32to32 | none | none | plates 64.00/52.00 | one belt |
| hourglass-4to16 | r1 | r1 | | |
| hourglass-8to8 | r1 | r1 | | |
| hourglass-uneven | r1 | r1 | | |
| hourglass-wall | r1 | r1 | | |
| mod-engmod | r3 | r1 | | |
| mod-redmod | r2 | r1 | | |
| smelter-stack | r1 | r1 | | |

"(and c2's)": a bay holds two copies of its chain, c1 and c2, with the same nets short. "(rN)":
the round the entry is complete at with the judge fault below corrected, measured by patching it
in one process (an experiment, not the toolkit).

### Causes

- **c-lanes: the judge under-reads a net whose consumer is a port on two lanes.** `_ask_run`
  (`fkcore/steps.py`) offers a consumer's whole figure as demand on each of its lane nodes and
  caps what it carried at the figure afterwards. The flow solver fills the first port's two lanes
  up to twice its figure and starves the ports after it; the surplus is cut by the cap and
  counted nowhere. On chain-grnchain's stored layout: `fe_in` puts 25.57/s on the belt; `fe1/0`
  (asked 7.14/s) takes 12.78/s across its two lanes, `fe2/0` (13.81/s) and `fe3/0` (10.49/s) get
  6.39/s each: graded 19.92 of 25.57. No node of the lane graph binds. With each lane's demand
  set to its share of the figure (re-solved until it settles) the same layout carries 25.57/s
  and the entry is complete. Every short ore net in the table is this case: the iron and copper
  ore belts into the smelting stacks, asked the plan's ore figure (the port's `rate=`), every
  consumer met alone, the net's total short together. The oracle measured every one of these
  entries' outer consumers at its ask, which needs the ore nets to have carried their figure.
- **c-joint: the judge under-reads tiny nets run together.** bay-purbay's electric-furnace nets
  (`h_electric_furnace_` 0.96/s, `c2/p/0..3/x` 0.48/s down to 0.11/s, on belts shared with other
  nets) each carry their figure when solved alone, with no node near capacity, and fall to
  75% to 50% of it in the run of all nets of their colour.
- **Lane (bay-ldsbay, rounds 1 to 4).** The iron plate nets of the `fea` furnace column and the
  `sa` column it feeds (`fea/0..2/p`, `fea/pl_in_1..2`, `fe1`, `sa/0/o`) are pinned to one lane
  and asked 22.80/s: the `fea` furnaces' make at full speed (SPEC A2, P1 through the column's
  ports), and the `sa` column's need at full speed is the same 22.80/s. An express lane carries
  22.50/s, so the layout
  really carries 1.3% less than nominal, under the oracle's 5%. A turbo lane (30/s) carries it:
  round 5.
- **One belt (hourglass).** The router lays one trunk belt for the net: 47.63/s
  (hourglass-24to24) needs turbo (round 5); 64/s (hourglass-32to16, -32to32) is above one turbo
  belt (60/s), and the layout carries 52/s. `width 4` on the net line gives "not routed". The
  asks are the bench's.
- **Stored layouts only.** Beside c-lanes: the lab's chemical plants drop plastic onto a belt
  with one long-handed inserter each, graded 2.88/s (4.8/s chest to chest, times 0.6 for a hand
  of 4 onto a belt, `lanes._ONTO_BELT`), asked 4.66/s, the plant's make; the oracle measured
  4.47, 4.50, 4.40 and 3.63/s of plastic leaving one such plant (bay-ldsbay, bay-pubay,
  chain-puchain, mod-redmod), so the judge under-reads a long-handed inserter onto a belt
  (C5). bay-ldsbay's lab layout has the express-lane case above; mod-engmod's
  `fes/0/p` asks 15.02/s on a fast lane (15.00/s), the furnace putting on 1.80 of 1.82/s, carried
  by a blue lane from round 3.

### Asks corrected in the corpus

- mod-redmod `r_b`: 2.083/s, what its two RedB cells make at full speed (the judge graded
  2.1128/s design-bound). The entry needs admitting again.
- chain-puchain, bay-pubay: `rate=18.1452/s` on each green lane into the PU stack, half of the
  plan's 36.29/s of electronic-circuit for 2.25 PU/s a chain. Without it each lane was asked the
  whole stack's need at full speed capped by its own cells' make (34.6/s and 25.9/s a lane),
  above a turbo lane in chain-puchain. Outer asks unchanged.

## Toolkit 4.4.0: outer consumers only

**Changed 12-08:** each round is now a whole build as `fkcore/default_build.py` runs it (route, then the hands and tier steps with the round's settings, then power), and the judge and the oracle grade that build, not the route step's raw output (yellow belts, the route's own hands). Round 1 is the default build's own policy (hands and tier minimize, yellow); rounds 2 and 3 widen the tiers (red, then blue) and allow bulk hands; round 4 is the lab's policy (hands and tier maximize, every belt). The bays, chains and mods are in the table now too. Earlier tables judged the route step alone.

Every non-bay corpus entry routed by each toolkit in the rounds of `corpus/ROUNDS.json` (SPEC C6: a design passes at the first round whose every consumer end the offline judge meets at 99%). The offline column is the passing round, or the last round when none passes; the oracle column is that round's layout measured in the oracle (stated drivers metered, consumer sinks capped at their asks, warm settle; short under 95%, C2). Short ends as got/ask in items/s. Seconds per round; `=rN` is a round this toolkit cannot tell from round N (it takes none of the extra settings).

- **main**: toolkit 4.4.0 `7703419` router 5.0-w16.25

| Entry | Router | Passes at | Offline judge | Oracle | Oracle windows | Route s per round |
|---|---|---|---|---|---|---|
| balancer-4x4 | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| balancer-4x4-rory | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| bay-blubay | main | none | r4: bay_blubay/out_a 3.15/3.1985, bay_blubay/out_b 3.15/3.1985 | bay_blubay/out_a 2.97/3.1985, bay_blubay/out_b 2.96/3.1985 | 10 w, settled | r1 14.3, r2 15.6, r3 15.9, r4 15.8 |
| bay-efbay | main | r3 | r3: met | bay_efbay/out 0.67/0.73 | 8 w, settled | r1 8.8, r2 9.2, r3 9.3 |
| bay-grnbay | main | r4 | r4: met | met | 9 w, settled | r1 3.5, r2 4.1, r3 4.2, r4 4.4 |
| bay-ldsbay | main | r2 | r2: met | met | 10 w, settled | r1 13.6, r2 15.4 |
| bay-pmbay | main | r2 | r2: met | met | 11 w, settled | r1 6.3, r2 6.9 |
| bay-pubay | main | r4 | r4: met | met | 8 w, settled | r1 15.6, r2 15.8, r3 16.0, r4 16.3 |
| bay-purbay | main | none | r4: bay_purbay/out_a 1.65/1.7855, bay_purbay/out_b 1.65/1.7855 | met | 9 w, settled | r1 3.5, r2 3.9, r3 3.9, r4 4.0 |
| bay-redbay | main | r2 | r2: met | met | 9 w, settled | r1 2.1, r2 2.4 |
| bay-rfbay | main | r1 | r1: met | met | 9 w, settled | r1 19.5 |
| bay-yelbay | main | r1 | r1: met | met | 9 w, settled | r1 2.6 |
| chain-bluchain | main | r2 | r2: met | met | 11 w, settled | r1 7.0, r2 7.3 |
| chain-grnchain | main | r4 | r4: met | met | 8 w, settled | r1 1.8, r2 2.0, r3 2.1, r4 2.2 |
| chain-pmchain | main | r2 | r2: met | met | 8 w, settled | r1 4.2, r2 4.6 |
| chain-puchain | main | r3 | r3: met | met | 9 w, settled | r1 23.8, r2 23.7, r3 23.8 |
| chain-purchain | main | none | r4: purchain/pur 1.65/1.785 | met | 9 w, settled | r1 1.6, r2 1.8, r3 1.8, r4 1.9 |
| chain-redchain | main | r2 | r2: met | met | 8 w, settled | r1 1.0, r2 1.2 |
| chain-rfchain | main | r1 | r1: met | met | 9 w, settled | r1 17.0 |
| chain-yelchain | main | r1 | r1: met | met | 8 w, settled | r1 0.5 |
| hourglass-16to16 | main | r3 | r3: met | c14 0.79/1.4, c15 0.12/1.4 | 15 w, settled | r1 0.2, r2 0.2, r3 0.4 |
| hourglass-16to4 | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-24to24 | main | r3 | r3: met | met | 14 w, settled | r1 0.5, r2 0.6, r3 3.3 |
| hourglass-32to16 | main | r4 | r4: met | met | 12 w, settled | r1 0.5, r2 0.8, r3 6.1, r4 6.2 |
| hourglass-32to32 | main | r4 | r4: met | met | 21 w, settled | r1 0.5, r2 0.7, r3 3.5, r4 3.6 |
| hourglass-4to16 | main | r1 | r1: met | met | 8 w, settled | r1 0.1 |
| hourglass-8to8 | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-uneven | main | r1 | r1: met | c7 0.98/1.15 | 9 w, settled | r1 0.1 |
| hourglass-wall | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| mod-engmod | main | r2 | r2: met | met | 8 w, settled | r1 1.4, r2 1.3 |
| mod-redmod | main | none | r4: redmod/r_b 2.08/2.1128 | met | 7 w, settled | r1 2.0, r2 2.1, r3 2.2, r4 2.2 |
| smelter-stack | main | r1 | r1: met | met | 33 w, settled | r1 0.2 |
