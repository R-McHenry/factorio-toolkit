# fk

fk is a toolkit for designing Factorio factories and building them in a live game. A player, an
AI or a person, writes source and a build script; the toolkit turns them into layouts, judges
them, and puts them in the game. `SPEC.md` says what it promises: 234 promises, each with an id.

This is a new project, and it is yours. Its architecture, its module boundaries, its names and
its internal forms are your decisions. `SPEC.md` is the design the project answers to. Everything
else in this folder is material to draw on, and the folder stands alone: nothing outside it is
needed.

## What is in this folder

- **`SPEC.md`**: the design. A change in behaviour edits it in the same commit (D3).
- **`prototype\`**: an earlier implementation, kept read-only and outside this repo's history
  (it is in `.gitignore`). Everything the project needs from it is already here.
  - `prototype\MAP.md`: every file, with its opening docstring, its size, what it imports and
    its public names. Generated from the files; the place to find where a feature lives.
  - `prototype\DIFFERS.md`: the promises of `SPEC.md` the prototype does not meet, and what it
    does instead.
  - `prototype\fkcore\`: the core, about 107,000 lines of Python.
  - `prototype\native\fkroute\`: the router's Rust kernel, built as `prototype\fkroute.pyd`
    by `prototype\tools\native_build.py`.
  - `prototype\scenario\`, `prototype\fkview\lua\`, `prototype\fkcore\spider.lua`: the Lua
    that runs inside the game.
  - `prototype\fkcore\data\`: facts read from the game itself (Factorio 2.1.27): the catalog,
    entity facts, fluid boxes, blueprint fields, balancers. They are measurements, good to take
    whole. `prototype\tools\` holds the scripts that took them.

## The prototype as a source

The prototype works, and it holds solved problems that were expensive to solve: the router and
its lane physics, the judge, the oracle, the blueprint codec, the game link, the covers. Its
solutions are worth having.

Its structure is a different matter. It grew over many releases, and several times a new model
was added as a front end over the old one, which kept running underneath. So a file's place in
the prototype, its interfaces and its names say little about where the same work belongs here.
Pull from it selectively: a piece that fits the design comes across as it is or lightly
reshaped; a piece that carries an older form is written fresh against the spec, or left behind.
`DIFFERS.md` says which areas carry older forms.

Five things to know when reading it:

- Its docstrings and comments cite documents that are not here (`CORE-V1.md`, `PLAN-*`, release
  numbers, dates). The citations can be ignored; the spec is the only statement of intent.
- `prototype\fkcore\prelude.fk` and the machine, row and bus kinds in the core are the old
  form of the language. In the design every machine, row and cell is library source (part 17).
- The router is large and keeps a private form of its own. It may be carried whole and called
  as it is, behind one crossing that converts to and from the project's own forms.
- Automatic placement is not a feature this project needs: the player writes where each thing
  stands. So the prototype's placers (`fkcore\layout.py`,
  `fkcore\territory.py`, `fkcore\placer.py`, and `place.rs` and `territory.rs` in the kernel)
  have no place in this project.
- The prototype's steps read terrain on their own (`fkcore\terrain.py` is imported by the
  router, the covers and the build steps). In the design the toolkit hands the ground over as data and the build script decides
  what it means (part 20).

## Reading old code through Sonnet

The prototype is far larger than a context window, and reading it directly crowds out the design
you are holding. What tends to work: read `MAP.md` yourself, and send a Sonnet subagent (the
Agent tool with `model: "sonnet"`) for anything inside the old code. Sonnet can answer how a
feature works, find the functions that do a job, and bring code across: a direct copy, or a copy
with basic refactoring (renames, a split, dropped branches of an old form), written to the path
you name. You say what the piece is for and where it goes; Sonnet carries it. Several can run at
once on separate files.

## The first pass

The first pass is fast and runs on intuition.

- **The shape first.** The packages, modules, public functions and types, laid out from the
  spec, so that every promise has a named place in the code.
- **Then the interior**, filled from the prototype part by part.
- **No stages and no tests along the way.** Where a test will later belong, a comment marks it:
  `# TEST: <promise id> <what it would check>`.
- **Stubs are fine.** A function not yet written raises `NotImplementedError` under a
  `# STUB: <what it will do>` comment, so `STUB` and `TEST` can each be found with one search.
- **A private game.** The project may run its own headless Factorio server on this laptop
  (2.1.27, `C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe`), with
  its write-data under `C:\fk\.game`, started without a console window and stopped by the
  script that started it. Other `factorio.exe` processes on the laptop belong to other work.
- **One cheap signal:** the package imports.

The work continues past the skeleton into the interior without a pause between them. Commits go
to `main` as the work moves.

## Working here

Keep the work rolling, and report afterwards.

There is no time budget. Time spent building the thing well is never counted; what costs is time
spent idle, or spent building on a plan with a known gap in it. A part of the design that is not
built yet is something to build.

When the spec is silent about something the project needs, the call is yours. A line in
`NOTES.md` saying what was decided, and for which promise, keeps it findable.

Notes for later (a state file, release notes, memory) work best as facts: what happened, what it
cost, what tends to work.
