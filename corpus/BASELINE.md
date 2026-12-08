# Router baseline (`tools/corpus.py baseline`)

Every non-bay corpus entry routed by each toolkit in the rounds of `corpus/ROUNDS.json` (SPEC C6: a design passes at the first round whose every consumer end the offline judge meets at 99%). The offline column is the passing round, or the last round when none passes; the oracle column is that round's layout measured in the oracle (stated drivers metered, consumer sinks capped at their asks, warm settle; short under 95%, C2). Short ends as got/ask in items/s. Seconds per round; `=rN` is a round this toolkit cannot tell from round N (it takes none of the extra settings).

- **main**: toolkit 4.4.0 `10ea3d4` router 5.0-integ
- **branch**: toolkit 4.4.0 `3bd010f` router 5.0-w16.25

| Entry | Router | Passes at | Offline judge | Oracle | Oracle windows | Route s per round |
|---|---|---|---|---|---|---|
| balancer-4x4 | main | r1 | r1: met | met | 7 w, settled | r1 0.3 |
| balancer-4x4 | branch | r1 | r1: met | met | 7 w, settled | r1 0.3 |
| balancer-4x4-rory | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| balancer-4x4-rory | branch | r1 | r1: met | met | 7 w, settled | r1 0.3 |
| hourglass-16to16 | main | none | r4: c0 0.50/1.4 | c0 0.49/1.4 | 44 w, settled | r1 0.3, r2 1.8, r3 =r2, r4 =r2 |
| hourglass-16to16 | branch | r3 | r3: met | c14 1.30/1.4, c15 0.00/1.4 | 15 w, settled | r1 0.2, r2 0.2, r3 0.4 |
| hourglass-16to4 | main | r2 | r2: met | met | 7 w, settled | r1 0.1, r2 0.1 |
| hourglass-16to4 | branch | r1 | r1: met | met | 7 w, settled | r1 0.2 |
| hourglass-24to24 | main | none | r4: c15 1.50/2, c22 1.00/2, c23 0.00/2 | c15 1.49/2, c23 0.42/2 | 9 w, settled | r1 0.4, r2 5.7, r3 =r2, r4 =r2 |
| hourglass-24to24 | branch | r3 | r3: met | c23 1.17/2 | 14 w, settled | r1 0.4, r2 0.4, r3 2.5 |
| hourglass-32to16 | main | none | r4: c9 2.50/4, c14 3.00/4 | c9 2.71/4, c14 2.72/4 | 12 w, settled | r1 0.6, r2 14.9, r3 =r2, r4 =r2 |
| hourglass-32to16 | branch | none | r4: c15 3.75/4 | c0 2.91/4 | 17 w, settled | r1 0.6, r2 1.0, r3 7.3, r4 7.9 |
| hourglass-32to32 | main | none | r4: c3 0.50/2, c12 0.75/2 | c3 0.00/2, c12 1.23/2, c24 1.08/2 | 10 w, settled | r1 0.5, r2 7.3, r3 =r2, r4 =r2 |
| hourglass-32to32 | branch | r3 | r3: met | c31 1.18/2 | 21 w, settled | r1 0.5, r2 0.8, r3 4.1 |
| hourglass-4to16 | main | r1 | r1: met | met | 8 w, settled | r1 0.1 |
| hourglass-4to16 | branch | r1 | r1: met | met | 8 w, settled | r1 0.1 |
| hourglass-8to8 | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-8to8 | branch | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-uneven | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-uneven | branch | r1 | r1: met | c6 1.05/1.15, c7 1.05/1.15 | 8 w, settled | r1 0.1 |
| hourglass-wall | main | r1 | r1: met | met | 7 w, settled | r1 0.1 |
| hourglass-wall | branch | r1 | r1: met | met | 7 w, settled | r1 0.2 |
| smelter-stack | main | r1 | r1: met | error: TypeError: unsupported format string passed to NoneType.__format__ | - | r1 0.1 |
| smelter-stack | branch | r1 | r1: met | error: TypeError: unsupported format string passed to NoneType.__format__ | - | r1 0.2 |
