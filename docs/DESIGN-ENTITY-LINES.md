# One entity line: built, captured, hand-placed and Literal (design note, 2026-11-25)

Decided with Rory on 11-25 and built as 4.0.32 (`RELEASE-4.0.md`); "Decisions" below says what
was decided and "Build order" what stands. The proposal text is kept as it was put to him.

## The question

Rory, 11-24: "is this 'hand' language related to what fk compiles into? perhaps we should rethink
literals and combine the concept of a literal with built fk and hand placement."

Yes, it is related. The toolkit has four ways to write "this entity stands here", and three of
them are the same line with small differences.

| | Example | Written by | Position | Inserter direction |
|---|---|---|---|---|
| `.fkp` (what `fk build` writes) | `e smelt/m0 stone-furnace 5,8 recipe=iron-plate` | the tools | centre | facing (pickup side) |
| hand text | `stone-furnace 4 7 recipe=iron-plate` | a player | top-left tile | the way items move |
| Literal JSON | `{"name": "stone-furnace", "x": 5, "y": 8, "recipe": "iron-plate"}` | `fk capture`, or a player | centre | facing |
| blueprint string | `0eNq...` | the game, `bp.py` | centre | facing |

Inside the toolkit all four already become one record, `fkp.Entity` (key, name, x, y, dir,
attrs). Since 4.0.31 the hand text reaches it too (hand text -> blueprint -> Literal reader ->
`fkp.Entity`). So the internals need no rethink. What is not unified is what a player sees and
writes:

- **Settings have two vocabularies.** The `.fkp` and the `.fk` language say `filter=a|b`,
  `logistic=item<40`, `if=item<50`, `ug=in`. The hand text says `filter=a,b`, `lim=item<40`,
  `type=input`, and has no word for a circuit condition.
- **A Literal's names and ports are indices into a JSON list** (`"names": {"asm10": 37}`,
  `"ports": {"heavy": {"carrier": 12, "side": "e"}}`). Nobody can write or review that by hand,
  and an edit to the list shifts every index.
- **A hand file names no nets**, so the netlist checks (`connect`: is every consumer reached,
  does anything spill) cannot run on it. The Literal reader invents `inst/belt0`, `inst/hand3`.
- **A built instance cannot be taken over.** `fk capture design INST` writes it as JSON; nothing
  writes it as lines a player would edit, and nothing swaps the instance for the file.

## Today (4.0.29 to 4.0.31)

- `fk hand check FILE.txt`, alone or against the world; `fk hand dump --area A` and
  `fk look --hand` write the world as hand lines; `raw={...}` carries any game field.
- `fk paste FILE.txt`, `Literal<file="x.txt">` (machines named `asm1`, ...) and `fk sim paste`
  read the text.

## The proposal

**One line, one vocabulary, three owners.**

### 1. The line

The hand line stays the form a player writes, and takes the `.fkp`'s words:

    NAME X Y [DIR] [key=value ...]

    stone-furnace 4 7 recipe=iron-plate as=f1
    inserter 6 8 e net=plate logistic=iron-plate<200
    transport-belt 7 8 s net=plate port=out:s
    fast-inserter 9 8 n filter=uranium-238|uranium-235

- **Position stays the top-left tile, direction stays the way items move.** (Not what was
  decided: see decision 1. Built: `positions centre`, the `.fkp`'s centre and facing, is what the
  tools write; the top-left form still reads.) The argument made here was that a hand writer gets
  centres and facings wrong: a 2x2 centres on a whole number, a 3x3 on a half, and a blueprint
  inserter faces where it picks from.
- **Settings are the `.fkp`'s:** `recipe`, `filter=a|b`, `logistic=`, `if=`, `read=`, `ug=in|out`,
  `config=` / `raw=` for the rest. Two words stay the hand text's own, because the `.fkp` has
  only `config=` JSON for them: `bar=4` and `request=item:n|item:n`. The old hand words (`lim`,
  `type`, `req`, `filter=a,b`, `sfilter`, `prio`) keep reading, so juniper's 75 files still work;
  the dump writes the new ones.
- **`as=NAME`** names an entity: `shop.f1` is then a net end. It replaces `"names"` indices.
  Unnamed machines keep the automatic `asm1`, `furnace1`.
- **`port=NAME:SIDE`** on a belt or pipe line makes it a port of the Literal (`shop.out`). It
  replaces `"ports"` indices.
- **`net=NAME`** on a carrier is optional. Given, the netlist checks run on the file as they do
  on a build. Left out, the reader groups touching belts and pipes as it does now.
- **A first line `at X,Y`** (optional) says where the file's 0,0 stands. `fk paste` and
  `fk hand check` use it when no `--at` is given, and a dump writes it. A file then carries its
  own place, and a paste records a tight area (today a world-tile file pasted at 0,0 records an
  area from 0,0 to its far corner).
- **Rails and other 16-way things:** `dir=NNE` (the `.fkp`'s word, a facing) beside `n e s w`.
- **Circuit wires:** `w red A B` lines between `as=` names, as the `.fkp` has `w` records. Until
  that is built, a capture with wires stays JSON and says so.

### 2. Three owners of the same lines

"One source owns every tile" already is the toolkit's rule. With one line format the three
kinds of placed thing differ only in who may rewrite the lines:

| Owner | The lines live in | Who rewrites them |
|---|---|---|
| a module instance | the `.fkp`, under `inst/...` and `~net` keys | the build, every time |
| a Literal | a text file the `.fk` names | the player; the build never touches it |
| nobody yet | the world | whoever captures it |

And the moves between them become one command each:

- **world -> file:** `fk hand dump --area A --to x.txt` (built).
- **file -> world:** `fk paste x.txt` (built).
- **file -> design:** `shop = Literal<file="x.txt"> @(x, y)` (built).
- **built instance -> file (new, "eject"):** `fk hand dump --design INST --to x.txt` writes the
  instance's machines and its own routes as lines, with `net=` and `as=` filled in from the
  build. Replacing `INST = Kind<...>` by `INST = Literal<file="x.txt">` at the same origin then
  pastes as all `same`: the player owns those tiles from then on and can move a belt by editing
  a line. `fk capture design` already collects exactly these entities.
- **file -> module (later, not proposed now):** reading a hand file back into parametrised
  modules is inference, and nothing needs it yet.

### 3. What a Literal becomes

A Literal is "lines a player owns", in a text file. JSON entity lists and blueprint strings keep
reading (captures, the golden tests and the reference blueprints use them), and `fk capture`
writes text when the selection has no circuit wires. LANGUAGE.md's Literal section shrinks to
the line format plus "a blueprint string also reads".

## Decisions for Rory

1. **Top-left tile and movement direction in the written line** (recommended), or the `.fkp`'s
   centre and facing everywhere so there is literally one line?
   **Decided: the `.fkp`'s, stated in the file** (Rory: "consistent explicit origins makes the
   most sense"). The recommendation rested on a wrong account of the two faults that started
   this. They were: a centrifuge that had no entry in bp.py's size table, so its centre came out
   a tile off and its ghost overlapped the input inserter; and an inserter with no pole in
   reach. The first is a fault of the top-left form itself (it needs a size table to find the
   centre); the second has nothing to do with positions. Neither was a facing mistake.
2. **The `.fkp`'s setting words in the hand line, old words still read** (recommended), or keep
   the hand words as they are and only add `as`, `port`, `net`?
3. **`fk capture` writes text by default** when there are no wires (recommended), or stays JSON
   until wires are carried too?
4. **Eject** (`fk hand dump --design INST`): build it now (recommended: it is what makes
   "built fk" and "hand placement" one thing), or wait for a player to ask?
5. **`fk look`'s default.** Rory raised making the hand dump look's default mode. Recommended:
   keep the picture as the default and `--hand` for the lines, because the picture is what
   shows a design against the world; revisit if the swarm's hand players use `--hand` more than
   the picture.
6. **The name.** "hand" is juniper's folder name. The format could be called the entity lines
   and the command stay `fk hand`, or the command could move (`fk lines`). Recommended: keep
   `fk hand`; it is what the players already type.

Decisions 2 to 6: Rory, 11-25, "you can build all the rest": 2 built as recommended; 3 built as
`--into FILE.txt`, the default left JSON (the capture tests and `box=` cuts are written against
it); 4 built; 5 and 6 as recommended (the picture stays `fk look`'s default, the command stays
`fk hand`).

## Build order

All eight are in 4.0.32 except as noted: f's default switch is not made, and the ejected
instance's nets are not rewritten in the `.fk`.

Each step lands on main on its own and leaves every earlier file readable.

| Step | What | Size |
|---|---|---|
| a | the `.fkp`'s setting words in the hand line (read both, dump the new); `if=`, `read=`, `request=` | small |
| b | `as=NAME` and `port=NAME:SIDE`; the Literal reader takes names and ports from the lines | small |
| c | the `at X,Y` line; paste and check use it; the dump writes it | small |
| d | `net=NAME` on carriers, and the netlist checks in `fk hand check` | medium |
| e | eject: `fk hand dump --design INST`, and a test that the swap pastes as all `same` | medium |
| f | `fk capture` writes text; LANGUAGE.md and TOOLKIT.md rewritten around the line | small |
| g | `w` wire lines | medium |
| h | `dir=` for rails | small |

a, b and c are independent of the decisions above except 2. d and e are the ones that change
what a player can do: d makes a hand file as checked as a build, e lets a player take over what
the toolkit built.

## What this does not solve

- The check still knows nothing about fluid boxes or belt direction in a hand file until `net=`
  is written (step d) and `connect`'s leak checks run.
- A hand file has no rates. `fk rates` needs recipes and nets, which d gives; whether to run it
  on a Literal is a later question.
- Juniper's path finder (`hand/path.py`) and occupancy maps are a separate matter: `fk build --with
  'route --try X,Y:X,Y'` and `fk hand dump` cover what they do, but nobody has checked that juniper
  would get the same answers.
