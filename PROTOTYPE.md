# The prototype against the spec

`SPEC.md` is the design. The code in this repository is the 5.x prototype: it was built to
`SPEC-5.md`, and its tests name that file's promises. This file lists the promises of `SPEC.md`
that the prototype does not meet, so the spec itself says nothing about any implementation.

The prototype is a reference: an oracle for the router, the placer and the judge, and a place
to look up how a problem was solved. Its source files, tests, library and player docs are data
of the old forms.

## Promises the prototype does not meet

| part | promises | what differs in the prototype |
|---|---|---|
| 1, 2 | G3, G8, G25, G26 | `size WxH` and corner hints on `main`; removed on `refs/heads/claude/merge-1212` |
| 3 | R1, R4 | machines are core kinds; the inserter of a single machine is set in source |
| 4, 5 | N1, A5, A6, A9 | a connection is a machine, a chest or a port; `intermittent` states no rate |
| 6 | J7 | the judge is handed layouts with their modules |
| 8, 11 | H3, P2 | sharing, width and lane are asked in source (`lanes`, `width`, `lane`) |
| 10 | B4, B11 | stages cut with `dnp`; no search by instance path |
| 10 | B19, B20, B21 | `.fkb` under the Python script on `main`; done on `refs/heads/claude/retire-fkb-1f40c1` |
| 10 | O6 | Lua mode stands machines, chests and modules as kinds |
| 13 | W1 | writes beside the paste exist as calls of `fkcore\link.py` and are not named in a spec |
| 15 | K13 to K18, K20, K21, K23 | the planner has its own paste, place and readers; a plan plays only on the planner; a fixed list of watched items |
| 16 | Q6, Q12 | a power cover is one network; domains and `copper` lines in source |
| 17 | M6, M8 to M15, M17 to M19, M21, M23 to M31 | machine, row and bus kinds in the core; `auto` counts; sealed modules; no cell ports, power ports or `data`; stage words and cover lines in source |
| 18 | X1 to X6, X8 to X14, X16, X17 | several readers with their own game calls; no found nets; two records of what was pasted |
| 19 | Y4, Y5, Y8, Y11 to Y17 | wires the core adds (`when`, `guard`, gated nets); typed combinators; a wire pass after each paste |

## Kept across

The router and the placer each keep a private form behind one crossing. A new implementation
may call them as they are.
