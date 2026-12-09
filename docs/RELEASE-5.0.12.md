# 5.0.12: plays on the Linux host (2026-12-09)

`fk sim` runs plays on the game host (computah-ct), with Factorio 2.1.27 headless at
`/home/computah/factorio/2.1.27`, the same build (88162) as the laptop's. TOOLKIT.md has a new
section, "Plays on the Linux host".

## Fixes in fkcore/sim.py

- **A second load in one process failed silently.** The killed server lingers as a zombie, which
  still answers signal 0, so `start` said "already running" with nothing running. `_alive()` on
  POSIX now reaps its own child and reads `/proc/PID/stat`, and a zombie counts as gone.
  Reproduced on 5.0.10, fixed here.
- **The server and the play's runner** start in their own session (they outlive a closed ssh) at
  niceness `FK_SIM_NICE`. On Linux the default is 19, so they take only what the live servers leave;
  0 keeps the caller's niceness.
- **Portal mods** default to `~/.factorio/mods` on POSIX. `FK_PORTAL_MODS` names another folder.

## Measured

Same script, same start.zip, laptop and host: identical paste, minute lines, Lua read and stock.
- At 1x, 2 game minutes took the same time on both.
- At speed 1000 the host is about 2.2 times slower than the laptop.
- Host load rose from about 6 to about 7 during a play, and the live servers' CPU was unchanged.
- Run one play at a time.

## Tests

- test_sim_posix: 15 tests; on the laptop 13 pass and 2 that need Linux are skipped, and all 15
  pass on the host.
- Passing: test_sim, test_ghost_wires, test_togame, test_paste, test_hand, test_examples_docs.
