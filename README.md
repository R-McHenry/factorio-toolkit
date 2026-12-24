# fk

fk is a toolkit for designing Factorio factories and building them in a live game. The player, an
AI or a person, writes text files:

- a **design** (`.fk`): which machines stand where, and the nets that join them;
- a **make script** (Python): routes the nets with belts, inserters and pipes, checks that each
  carries what it is asked for, places poles and roboports, and writes a layout;
- a **plan** (`.plan`): pastes layouts into a game, waits on what is built or made, and saves.

The toolkit never chooses where a machine stands. It places what joins the machines, and says
where the result falls short.

## What it needs

- Python 3.12. Only `fk picture`, which draws a layout with the game's own graphics, needs
  packages: `pip install frida pillow`. It runs on Windows only; `fk draw` draws a layout as a plan (SVG) anywhere, with no
  packages and no game.
- Factorio 2.1 with Space Age, for the commands that read, build in or draw with a game. It is
  found where Steam puts it on Windows; anywhere else, set `FK_FACTORIO` to the game's executable.
- Rust, if you want the faster router: `python tools/native_build.py` builds it. Without it the
  router runs in Python.

## A first design

Commands run from this folder. Save this as `pipes/pipes.fk`:

```
import Assembler, Provider, Requester from "machines.fk"

plates = Requester<item=iron-plate, count=40> @(0, 0)
pipes = Assembler<entity=assembling-machine-1, recipe=pipe> @(4, 0)
store = Provider @(8, 0)

net iron: plates.take rate=1/s -> pipes.feed
net out: pipes.take -> store.fill
```

Compile it, with only what a new game has researched:

```
python -m fk compile pipes/pipes.fk --research none
```

It ends in `verdict: complete`: both nets carry what they are asked for. The one finding says that
nothing in the design makes power. The layout is `pipes/out/pipes.fkp`, a text file with a line
for each entity.

## A game to build in

The planner is a private copy of Factorio with no window, which stands still except when told to
run. This starts one on a new map with a starting kit, draws what stands there as text, and stops
it:

```
python -m fk sim start --kickoff --folder pipes
python -m fk look -20,-20,40,30 --sim --folder pipes
python -m fk sim stop --folder pipes
```

## Finding out more

- `python -m fk help` is the place to start; `help design`, `help compile` and `help plan` are the
  three languages, and `help commands` lists every command.
- [SPEC.md](SPEC.md) says what the toolkit promises. Each promise has an id, and the tests name
  the ones they check.
- [docs/API.md](docs/API.md) lists every call a make script can use.

## What is in this folder

| Folder | What it holds |
|---|---|
| `fk/` | the toolkit; `fk/library/` is the library of machines, rows and power plants |
| `native/` | the router's Rust kernel |
| `corpus/` | stored designs the router is scored on |
| `scripts/` | recipes a make script can import or copy |
| `tests/`, `tools/` | the tests; the tools that read facts out of the game and write the docs |
| `story/`, `ember/`, `spine/` | factories designed and played with the toolkit |

An earlier implementation is on the `prototype` branch.

## Licence

MIT: see [LICENSE](LICENSE).
