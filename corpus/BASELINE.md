# Router baseline (`tools/corpus.py baseline`)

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
