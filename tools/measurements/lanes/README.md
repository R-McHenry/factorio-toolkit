# Lane measurements (data; the judge does not use them)

Game measurements (Factorio 2.1.27, the oracle's private game) of how inserters behave on
loaded belt lanes, taken in judge pass 11 and judge pass 16 (2026-12-13). The judge and the
router once read two fits of these figures (`rates.onto_busy_lane` with `BUSY_LANE_P` and
`LOCK_SHARE`; `rates.from_moving_lane` with `MOVING_LANE_C`). The owner took them out ("I don't
think the judge should use statistical estimate", router pass 18): the judge now uses only what
follows from the belt (a drop delivers at most the lesser of its rate and the lane's room past
it; a belt too thin for its asks serves its consumers first come first served along it). Nothing
in `fk` reads this folder. It is kept so a later rule can be checked against the game.

The scripts were run from a scratch folder and still name it and `C:\fk` in their paths; they
need the oracle (`FK_FACTORIO`) and are not part of the suite.

## judge11/ (judge pass 11: a drop onto a busy lane; a pick from a moving lane)

- `busy.py RESEARCH OUTDIR [belt] [arms] [rates]`: one design of many fixtures; a belt's right
  lane fed at its west edge at a written rate by the oracle's lane feed (packed runs), an
  inserter dropping across onto the same lane; what the inserter delivers. Results: `none_basic`,
  `none_fast`, `all_basic` (and their `.log`).
- `busy2.py RESEARCH OUTDIR [belt] [arms] [configs]`: the lane loaded instead by fast and basic
  inserters upstream at full pace ("F.B;..." counts), the test inserter downstream. Results:
  `none2`, `all2`.
- `pick.py`: the pick variant, an inserter taking from a lane loaded by inserters upstream.
  Result: `pick_none` (no loss: basic, long and fast hands took their figure whenever it passed).
- `fit.py`: the exponent fit over the 72 busy2 cases (p = 4, rms 12%; plain minimum 16%).
- `hg.py`, `hg_corpus.log`, `hourglass-uneven.fkp`, `smelter-stack.fkp`, `noorc.log`,
  `lanes_of.py`, `t1/`: the corpus cases and helpers.

The table (basic belt, 7.5/s a lane, research none, hand 1; delivered/s by upstream load and
who made it, f fast, b basic inserters):

| load | made by | inserter | long | fast, bulk |
|---|---|---|---|---|
| 0 | - | 0.856 | 1.250 | 2.500 |
| 0.86-2.50 | 1b, 2b, 1f | 0.856 | 1.250 | 2.500 |
| 2.57 | 3b | 0.856 | 1.239 | 2.461 |
| 3.42 | 4b | 0.856 | 1.206 | 2.356 |
| 4.21 | 1f 2b | 0.856 | 1.250 | 2.500 |
| 4.28 | 5b | 0.856 | 1.144 | 1.711 |
| 5.00 | 2f | 0.833 | 1.250 | 2.500 |
| 5.07 | 1f 3b | 0.856 | 1.072 | 2.072 |
| 5.13 | 6b | 0.856 | 1.144 | 1.711 |
| 5.83 | 2f 1b | 0.833 | 0.833 | 1.667 |
| 5.92 | 1f 4b | 0.856 | 0.856 | 1.500 |
| 5.99 | 7b | 0.856 | 0.861 | 1.500 |
| 6.67 | 2f 2b | 0.833 | 0.833 | 0.833 |

Research all (hand 4, bulk 12), upstream basic inserters (2.8/s each) or one fast (6.0/s):
load 0: 2.800, 3.733, 6.000, 6.933 (inserter, long, fast, bulk); 2.8: 2.800, 2.800, 3.911, 4.400;
5.6: 1.400, 1.400, 1.667, 1.800; 6.0: 1.200, 1.511, 1.489, 1.533; 7.0: 0.467, 0.467, 0.467, 0.533.
Lane filled in packed runs (research none), fast inserter at load 1.5, 3, 3.75, 4.5, 5.25, 6,
6.75/s: 2.5, 2.0, 1.5, 1.5, 1.0, 1.0, 0.5; basic 0.833, 0.75, 0.75, 0.5, 0.5, 0.5, 0.5; long 1.25,
1.0, 1.0, 1.0, 0.5, 0.5, 0.5. hourglass-uneven's p0 (fast, 4.8/s on its lane): 2.2/s.

## j16/ (judge pass 16: locked traffic; a short belt shared among its consumers)

- `gen.py NAME "r0,r1,.." "a0,a1,.."`, `batch.sh`, `b1.txt`, `b2.txt`, `des/`: 14 small
  hourglasses fed short (one belt, fast drivers metered, chest consumers capped at their asks:
  long hands asked 0.6/0.8/1.15, fast ones 2.0/2.2), routed and measured; `des/eN.meas.log` are
  the oracle's figures. 54 consumer figures; first come first served along the belt is off by a
  mean 0.055/s, at most 0.30/s (e.g. 3.2/s past three long hands asked 1.15: game 1.0, 1.05,
  1.15; 8.0/s past eight: 1.15 x6, 0.9, 0.2).
- `fccheck.py`, `fcc2.py`, `fit.py`: the judge's figures against those (the share rule's fit,
  c = 0.52, mean error 0.033/s).
- `meas.py`, `meas2.py`, `measi.py`, `peek.py`, `m_*.log`, `p_r*.log`, `c_*.txt`: locked
  traffic and the corpus checks (smelter-stack round 2 against round 4, hourglass-uneven,
  mod-redmod, chain-pmchain). Locked cases (research none): a fast inserter behind two fast ones
  at 2.5/s onto 5.0/s delivers 2.5; behind two at 2.4/s, 2.4; behind fast ones at 2.4 and 2.0/s,
  2.4; behind fast ones metered at 2.0, 1.6, 1.2/s, 2.2. Research all, a basic inserter behind
  two basic ones at 2.8/s: 1.4 against a room of 1.9.
