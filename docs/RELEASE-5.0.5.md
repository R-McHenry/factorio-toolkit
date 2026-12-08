# 5.0.5: dnp tears down, and patches keep their settings (2026-12-08)

## dnp tears down

`dnp` is the staged build's word for "not in this stage". What stands on a DNP piece is now
ordered out by the next apply, and robots take it up. Before, it stood, read `dnp-standing`, until
`fk build --confirm`. A ghost on a DNP piece is cancelled, as before. Only the design's own entity
is judged this way: its name at its position.

Marking a component `dnp` (`fk dnp FILE INST`, or `dnp` in the source) is the way to take it down.

`cover power --trim` marks a pole that powers nothing built and joins nothing built `dnp=1`. Such
a pole standing from an earlier stage is now taken up too.

## A script's patch keeps its settings (exp10, P5-NOTES 8)

The `floorplan` step clears every circuit setting and writes the source's `set` lines again
(`circuits.lay`). Rows a `.py` build's patch had changed (`patch=`) got the source's value back
while keeping their `patch=` mark. exp10's `logistic=inserter<10` came out as
`electric-mining-drill<4`, and the maker built 133 inserters behind a cap that counted drills.

Patched rows now keep their circuit settings. One `circuits` line in the build report names each
row where the source differs. exp10's build had three such caps.

## Tests that waited three minutes

The paste tests have no game behind them. Since 3.2.1 a settings read waits `link.FILE_WAIT`
(180 s) for the game's answer file, so each apply in a test sat out three minutes. `test_apply`,
`test_paste`, `test_cleanpaste`, `test_own` and `test_dnp` now make the read give up at once, and
take seconds. The toolkit is unchanged: `apply` already handled the failed read.

## Measured

- router_tests: 849 of 849.
- spec_status: 0 red.
- These pass: test_dnp, test_sense, test_stage, test_stage_cover, test_togame, test_circuits,
  test_circuit_stack, test_open_circuits, test_script, test_examples_docs, test_contract,
  test_apply, test_paste, test_cleanpaste, test_own.
- Steps golden: identical.
