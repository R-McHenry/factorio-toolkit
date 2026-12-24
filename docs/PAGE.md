# The atlas's page

`fk/atlas/page/` is the page `fk atlas` serves: plain HTML, CSS and JavaScript modules, the map in WebGL2. There is no
build step and nothing comes from the internet. The game's icons are not in the folder; the server reads them from the
installed game. `fk help atlas` has the keys and the searches. What the page reads is in `docs/BUNDLE.md`.

## Working on it

`python -m fk atlas PATH ...` serves the files as they are on disk, so an edit needs only a reload in the browser.
`--page DIR`, or the variable `FK_ATLAS_PAGE`, serves another copy.

- The page reads `bundle/` and `icons/` beside itself and listens to `events`. With `?bundle=ADDRESS` it reads the bundle
  there, takes icons from `/icons/NAME.png` and listens to nothing: any plain file server will do. An icon that is missing
  is drawn as letters.
- After the `#` stands the whole view: place, zoom, colours, layers, selection, clock, panels.
- `window.atlas` is the running page. `await atlas.view.bench(5)` in the console measures drawing speed.

| `js/` | |
|---|---|
| `main.js`, `ui.js` | start; the bars, docks and keys |
| `state.js` | the one shared state and its copy in the address. Panels listen to it and do not call each other |
| `data.js` | reads a bundle. A `Work` is one design judged once, a `Block` one layout made from it |
| `server.js` | listens to `fk atlas`: files written anew, blocks judged |
| `app.js` | what is open, and the answers every panel asks for |
| `select.js`, `query.js` | a selection or a search turned into the pieces it lights |
| `flow.js` | which lane hands on to which, read off the map, for blocks with no `lanes.json` |
| `view.js`, `gl.js`, `overlay.js` | pointer and zoom; the WebGL drawing; words and marks over it |
| `modes.js`, `palette.js`, `icons.js`, `places.js` | colours of each mode; block shapes, ground, reach |
| `panels/` | `tree nets faults source plan found` on the left (`verdicts` is a part of `faults` and `inspector`), `inspector legend` on the right, `time` below, `schematic` |

## While fk works

- The bar at the top counts the blocks judged. The map is there from the start; figures and findings fill in.
- Opening a block that waits has it judged next.
- When a source or the run changes, the page takes in what is new and keeps the place, the clock and the selection. A
  block being judged again keeps its earlier figures until the new ones come.
- When the server stops, the page keeps what it had. It goes on by itself when the server runs again.

## What the figures are

- **Asked, planned, can carry, measured** are fk's own, from `rates.json`, and always carry those names.
- **Load** is fk's lane load over lane capacity. A block fk did not judge shows no figure.
- **Items** on lanes are fk's where a block has them, else worked out from the map; the legend says when that is so.
- **At full speed** in the schematic is worked out in the page from recipes and machine speeds, without modules and
  beacons.
- **At the clock** is the run's own production at that moment, shared among the machines that make an item.

## What it says of a net

| | |
|---|---|
| Not routed | no route is there |
| Joined only in part | some ends are not joined; the row says how many, and what the rest gets |
| Joined but for 3 drills left out | the ends it lacks belong to pieces its layout does not have |
| Short | joined, and carries less than it is asked |
| Leaks | runs into places where it should not |

A block that lacks nothing else is "Complete but for 3 drills left out", in amber. fk's own verdict on it is still short.
Hollow outlines on the map show such pieces: amber when no layout has them, grey when they are in a layout not pasted
here. The layer "Left-out pieces" switches them.

The names of the ends that are not joined are read from the message of the `partly-connected` finding
(`not connected: A -> B: why; ... N more`, `fk/judge/calls.py`).

## Narrow windows

Below 1100 px the left panel starts closed and lies over the map when opened. Below 820 px the right one does too:
"Details" opens it, and so does choosing something. A view of the whole factory stays one when the window changes.
