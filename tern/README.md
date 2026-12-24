# Tern

A planned run of Factorio: Space Age, played with fk by Claude. This is the copy of 2026-12-23, 14:20,
with the save its plan resumes from at 2h35m. The run went on elsewhere after that.

| | |
|---|---|
| `ts.plan` | the plan as it was being played; `tern.plan` is the same run as `make_plan.py` writes it |
| `notes/HANDOFF.md` | where the run stood, what limited it and what came next: read this first |
| `notes/tips.md`, `friction.md` | what was learned about the game, and where the toolkit got in the way |
| `*.fk`, `ents/`, `make_*.py` | the designs and the scripts that compile them; `make_plan.py` writes the plan |
| `*.lua` | what the plan calls in the game |
| `out/*.fkp` | the compiled layouts the plan pastes |
| `out/b36.world` | what stands after the last design, as `tern.py` keeps it (a Python pickle), to go on designing |
| `game/` | the start save, and the checkpoint at 2h35m with its record |

## Going on from 2h35m

With Factorio 2.1.28 and `FK_FACTORIO` set, from the top of the repository:

    bash tern/game/restore.sh
    python3.12 -m fk sim start --folder .game/tern
    python3.12 -m fk sim play tern/ts.plan --folder .game/tern

- An edit to `ts.plan`, or to a `.lua` or `.fkp` file it had used by 2h35m, makes the play begin from the
  start. So does a change of line endings in them; `.gitattributes` keeps them as they are.
- A checkpoint goes an hour after its last use. `restore.sh` puts this one back.
- `play.py`, `look.sh` and some `make_*.py` hold paths of the machine they were written on (`C:\fk`).
- Left out: logs, older `.world` files and the compile store. Whether every `.world` can be made again from
  the scripts alone was not tried.
