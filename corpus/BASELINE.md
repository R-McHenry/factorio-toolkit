# Router baseline (`tools/corpus.py baseline`)

**Changed 12-08:** each round is now a whole build as `fkcore/default_build.py` runs it (route, then the hands and tier steps with the round's settings, then power), and the judge and the oracle grade that build, not the route step's raw output (yellow belts, the route's own hands). Round 1 is the default build's own policy (hands and tier minimize, yellow); rounds 2 and 3 widen the tiers (red, then blue) and allow bulk hands; round 4 is the lab's policy (hands and tier maximize, every belt). The bays, chains and mods are in the table now too. Earlier tables judged the route step alone.

Every non-bay corpus entry routed by each toolkit in the rounds of `corpus/ROUNDS.json` (SPEC C6: a design passes at the first round whose every consumer end the offline judge meets at 99%). The offline column is the passing round, or the last round when none passes; the oracle column is that round's layout measured in the oracle (stated drivers metered, consumer sinks capped at their asks, warm settle; short under 95%, C2). Short ends as got/ask in items/s. Seconds per round; `=rN` is a round this toolkit cannot tell from round N (it takes none of the extra settings).

- **main**: toolkit 4.4.0 `b9f39dd` router 5.0-integ
- **branch**: toolkit 4.4.0 `9f3d61e` router 5.0-w16.25

| Entry | Router | Passes at | Offline judge | Oracle | Oracle windows | Route s per round |
|---|---|---|---|---|---|---|
| balancer-4x4 | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| balancer-4x4 | branch | r1 | r1: met | met | 7 w, settled | r1 0.2 |
| balancer-4x4-rory | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| balancer-4x4-rory | branch | r1 | r1: met | met | 7 w, settled | r1 0.2 |
| bay-blubay | main | none | r4: bay_blubay/out_a 2.21/3.1985, bay_blubay/out_b 2.21/3.1985 | bay_blubay/out_a 2.99/3.1985, bay_blubay/out_b 2.96/3.1985 | 10 w, settled | r1 4.6, r2 4.8, r3 4.9, r4 4.6 |
| bay-blubay | branch | none | r4: bay_blubay/out_a 3.15/3.1985, bay_blubay/out_b 3.15/3.1985 | bay_blubay/out_a 3.00/3.1985, bay_blubay/out_b 2.99/3.1985 | 14 w, settled | r1 8.8, r2 9.2, r3 9.2, r4 10.1 |
| bay-efbay | main | none | r4: bay_efbay/out 0.73/0.95 | bay_efbay/out 0.73/0.95 | 9 w, settled | r1 4.1, r2 3.1, r3 4.4, r4 4.9 |
| bay-efbay | branch | none | r4: bay_efbay/out 0.73/0.95 | bay_efbay/out 0.72/0.95 | 8 w, settled | r1 11.3, r2 11.4, r3 15.0, r4 17.3 |
| bay-grnbay | main | r4 | r4: met | met | 9 w, settled | r1 1.9, r2 1.3, r3 1.5, r4 1.2 |
| bay-grnbay | branch | r4 | r4: met | met | 9 w, settled | r1 4.2, r2 4.4, r3 4.1, r4 4.3 |
| bay-ldsbay | main | r4 | r4: met | met | 8 w, settled | r1 5.0, r2 4.4, r3 4.3, r4 4.4 |
| bay-ldsbay | branch | r4 | r4: met | met | 8 w, settled | r1 10.1, r2 11.8, r3 12.8, r4 13.6 |
| bay-pmbay | main | none | r4: bay_pmbay/out 1.51/2.037 | bay_pmbay/out 1.52/2.037 | 12 w, settled | r1 1.8, r2 2.4, r3 2.1, r4 2.4 |
| bay-pmbay | branch | none | r4: bay_pmbay/out 1.51/2.037 | bay_pmbay/out 1.52/2.037 | 12 w, settled | r1 11.0, r2 12.0, r3 12.8, r4 9.5 |
| bay-pubay | main | none | r4: bay_pubay/out 0.00/4.5; failed bay_pubay/c1/green3|bay_pubay/c1/plastic, bay_pubay/c2/green3|bay_pubay/c2/plastic | bay_pubay/out 0.00/4.5 | 6 w, settled | r1 20.7, r2 18.2, r3 18.5, r4 21.1 |
| bay-pubay | branch | none | r4: bay_pubay/out 0.00/4.5; failed bay_pubay/c1/acid, bay_pubay/c2/acid | bay_pubay/out 0.00/4.5 | 6 w, settled | r1 24.9, r2 24.2, r3 24.1, r4 29.0 |
| bay-purbay | main | none | r4: bay_purbay/out_a 0.71/1.7855, bay_purbay/out_b 0.71/1.7855 | bay_purbay/out_a 1.12/1.7855, bay_purbay/out_b 1.12/1.7855 | 21 w, settled | r1 1.3, r2 1.1, r3 1.3, r4 1.1 |
| bay-purbay | branch | none | r4: bay_purbay/out_a 1.65/1.7855, bay_purbay/out_b 1.65/1.7855 | met | 11 w, settled | r1 3.4, r2 3.8, r3 3.8, r4 3.8 |
| bay-redbay | main | r4 | r4: met | met | 7 w, settled | r1 0.7, r2 0.6, r3 0.6, r4 0.6 |
| bay-redbay | branch | r4 | r4: met | met | 7 w, settled | r1 1.6, r2 1.9, r3 1.9, r4 1.9 |
| bay-rfbay | main | none | r4: bay_rfbay/out_a 0.87/0.9595, bay_rfbay/out_b 0.87/0.9595; failed bay_rfbay/c1/lube, bay_rfbay/c2/lube | bay_rfbay/out_a 0.00/0.9595, bay_rfbay/out_b 0.00/0.9595 | 6 w, settled | r1 9.0, r2 9.6, r3 10.4, r4 12.8 |
| bay-rfbay | branch | none | r4: bay_rfbay/out_a 0.87/0.9595, bay_rfbay/out_b 0.87/0.9595; failed bay_rfbay/c1/lube, bay_rfbay/c2/lube | bay_rfbay/out_a 0.00/0.9595, bay_rfbay/out_b 0.00/0.9595 | 6 w, settled | r1 70.1, r2 46.8, r3 59.2, r4 60.9 |
| bay-yelbay | main | r1 | r1: met | met | 9 w, settled | r1 0.8 |
| bay-yelbay | branch | r1 | r1: met | met | 9 w, settled | r1 4.2 |
| chain-bluchain | main | none | r4: bluchain/blu 2.21/3.199 | bluchain/blu 2.95/3.199 | 9 w, settled | r1 3.0, r2 2.7, r3 3.4, r4 3.2 |
| chain-bluchain | branch | none | r4: bluchain/blu 3.15/3.199 | bluchain/blu 2.95/3.199 | 9 w, settled | r1 11.3, r2 9.5, r3 10.5, r4 10.2 |
| chain-grnchain | main | r4 | r4: met | met | 8 w, settled | r1 0.8, r2 0.7, r3 0.7, r4 0.7 |
| chain-grnchain | branch | r4 | r4: met | met | 8 w, settled | r1 2.1, r2 2.6, r3 2.1, r4 2.1 |
| chain-pmchain | main | none | r4: pmchain/pm 0.76/1.019 | pmchain/pm 0.75/1.019 | 9 w, settled | r1 1.3, r2 1.1, r3 1.1, r4 1.1 |
| chain-pmchain | branch | none | r4: pmchain/pm 0.76/1.019 | pmchain/pm 0.76/1.019 | 10 w, settled | r1 4.7, r2 5.1, r3 5.5, r4 5.5 |
| chain-puchain | main | none | r4: puchain/chips 0.00/2.25; failed puchain/green3|puchain/plastic | puchain/chips 0.00/2.25 | 6 w, settled | r1 4.6, r2 4.4, r3 4.4, r4 4.3 |
| chain-puchain | branch | none | r4: puchain/chips 0.00/2.25; failed puchain/acid | puchain/chips 0.00/2.25 | 6 w, settled | r1 38.7, r2 33.5, r3 48.8, r4 40.8 |
| chain-purchain | main | none | r4: purchain/pur 0.71/1.785 | purchain/pur 1.12/1.785 | 20 w, settled | r1 0.4, r2 0.4, r3 0.4, r4 0.4 |
| chain-purchain | branch | none | r4: purchain/pur 1.65/1.785 | met | 8 w, settled | r1 1.3, r2 1.4, r3 1.5, r4 1.6 |
| chain-redchain | main | r4 | r4: met | met | 7 w, settled | r1 0.4, r2 0.4, r3 0.3, r4 0.4 |
| chain-redchain | branch | r4 | r4: met | met | 7 w, settled | r1 0.9, r2 1.1, r3 1.1, r4 1.1 |
| chain-rfchain | main | none | r4: rfchain/frames 0.87/0.96; failed rfchain/lube | rfchain/frames 0.00/0.96 | 6 w, settled | r1 4.3, r2 4.2, r3 4.6, r4 5.9 |
| chain-rfchain | branch | none | r4: rfchain/frames 0.87/0.96; failed rfchain/lube | rfchain/frames 0.00/0.96 | 6 w, settled | r1 30.3, r2 29.3, r3 23.1, r4 22.0 |
| chain-yelchain | main | r1 | r1: met | met | 8 w, settled | r1 0.2 |
| chain-yelchain | branch | r1 | r1: met | met | 8 w, settled | r1 0.4 |
| hourglass-16to16 | main | r2 | r2: met | c0 0.96/1.4 | 7 w, settled | r1 0.2, r2 1.4 |
| hourglass-16to16 | branch | r3 | r3: met | c14 0.79/1.4, c15 0.12/1.4 | 15 w, settled | r1 0.2, r2 0.2, r3 0.5 |
| hourglass-16to4 | main | r2 | r2: met | met | 7 w, settled | r1 0.1, r2 0.1 |
| hourglass-16to4 | branch | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-24to24 | main | r2 | r2: met | c23 0.00/2 | 8 w, settled | r1 0.3, r2 5.0 |
| hourglass-24to24 | branch | r4 | r4: met | c0 1.00/2 | 9 w, settled | r1 0.3, r2 0.4, r3 2.4, r4 2.3 |
| hourglass-32to16 | main | r4 | r4: met | met | 14 w, settled | r1 0.6, r2 13.1, r3 13.2, r4 13.4 |
| hourglass-32to16 | branch | r4 | r4: met | met | 12 w, settled | r1 0.6, r2 0.9, r3 6.7, r4 6.7 |
| hourglass-32to32 | main | r2 | r2: met | c3 1.87/2, c31 1.63/2 | 9 w, settled | r1 0.5, r2 6.5 |
| hourglass-32to32 | branch | r4 | r4: met | met | 21 w, settled | r1 0.5, r2 0.8, r3 3.8, r4 3.8 |
| hourglass-4to16 | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-4to16 | branch | r1 | r1: met | met | 8 w, settled | r1 0.1 |
| hourglass-8to8 | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-8to8 | branch | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-uneven | main | r1 | r1: met | met | 9 w, settled | r1 0.1 |
| hourglass-uneven | branch | r1 | r1: met | c7 0.98/1.15 | 9 w, settled | r1 0.1 |
| hourglass-wall | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-wall | branch | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| mod-engmod | main | none | r4: engmod/eng_a 0.89/1.5744, engmod/eng_b 0.89/1.2596 | engmod/eng_a 1.22/1.5744 | 7 w, settled | r1 0.4, r2 0.3, r3 0.3, r4 0.3 |
| mod-engmod | branch | none | r4: engmod/eng_a 1.45/1.5744 | engmod/eng_a 1.22/1.5744 | 7 w, settled | r1 1.3, r2 1.4, r3 1.4, r4 1.4 |
| mod-redmod | main | none | r4: redmod/r_b 2.08/2.1128 | met | 8 w, settled | r1 0.5, r2 0.5, r3 0.5, r4 0.5 |
| mod-redmod | branch | none | r4: redmod/r_b 2.08/2.1128 | met | 7 w, settled | r1 1.8, r2 1.9, r3 2.0, r4 2.0 |
| smelter-stack | main | r1 | r1: met | met | 25 w, settled | r1 0.1 |
| smelter-stack | branch | r1 | r1: met | met | 33 w, settled | r1 0.2 |
