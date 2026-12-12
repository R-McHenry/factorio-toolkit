# fkview: the viewer

The private game behind `fk picture` (SPEC section 14). `fkcore.picture` is the toolkit's call
and starts the viewer when no viewer answers; this folder is the viewer itself.

## How it works

- **Symbols.** Factorio ships `factorio.pdb` beside the exe. `pdb.py` reads it through the
  system `dbghelp.dll` (ctypes): every function's RVA and signature, struct layouts with field
  offsets, enum values. `xref.py` finds direct call sites and RIP-relative references,
  `disasm.py` disassembles a function with calls and globals named (capstone), and
  `dump_symbols.py` writes every symbol to a TSV. These found the calls below; the viewer
  itself only needs `pdb.py`, to resolve `viewer.WANTED` once per exe build (cached as
  `rvas-<sha256 prefix>.json` in the viewer's folder).
- **Process.** `viewer.Viewer` starts the client with Frida (`frida.spawn`), its own config and
  write-data folder, and loads `agent.js`. The agent:
  - creates the window off-screen as a no-activate tool window and hides it once the game runs
    (`halt-rendering-when-minimized=false` keeps the per-frame step running);
  - stubs `SteamAPI_RestartAppIfNecessary` and `SteamInternal_SteamAPI_Init`, so the client
    never talks to Steam (with the API up it synced the user's Steam Cloud blueprint library);
  - hooks `Game::postUpdate`, which `MainLoop::prepare` calls once a frame on the main thread,
    and runs queued jobs there.
- **Console.** The sequence `InputActionHandler::writeToConsole` uses: a 16-byte
  `PlayerSource {vftable, Player*}` and `CommandProcessor::process(&game->commandProcessor,
  &src, std::string)`. Lua errors are C++ exceptions caught by the game, so that call uses
  Frida's `exceptions: 'propagate'`; `Viewer.lua` wraps code in `pcall` and returns errors.
- **Screenshot.** The sequence `Scenario::savePreviewPicture` uses: a `ScreenshotRequest`
  emplaced into a `std::vector`, `RenderUtil::takeScreenshots(&vec, map, false)`, which draws
  into its own offscreen framebuffers and writes the file synchronously. The engine refuses
  more than 16384 px a side; with anti-aliasing (drawn at twice the size) a piece is at most
  8192 px, and larger pictures are pieces of whole cells joined with Pillow.
- **A picture.** `lua/build.lua` lays open ground, builds the blueprint at
  `apply._anchor`'s position (so cell (x, y) is tile (x, y)), revives the ghosts silently (no
  build smoke), puts module requests into their slots (2.0's `insert_plan`), and fills each
  entity's energy buffer, because an unpowered machine's alt-mode mark blinks with real time.
  Time stays paused (`game.tick_paused`), the force knows every recipe, and `lua/clear.lua`
  empties the surface after each picture.

## Facts found on the way

- The engine's `SurfaceIndex` is 0-based: Lua's `surface.index` minus one.
- Screenshot `scale` is 32 px a tile a unit; zoom 64 px a cell is scale 2, the sprites' own
  resolution.
- `ScreenshotFlags` are bit positions: 0 show_gui, 1 show_entity_info, 2 no_tiles,
  3 anti_alias, 4 daytime override, 5 water tick override, 11 hide_clouds, 12 hide_fog.
- Frida unpacks helpers under `%TEMP%` and sets ACLs the desktop app's private
  `%LOCALAPPDATA%` refuses: the viewer points `TEMP` at its own folder.
- A window hidden from creation, or minimized, stops `MainLoop::prepare` until the config
  line above is set.

## Measured (RTX 3080 Ti laptop, Factorio 2.1.27)

Viewer start 15 to 60 s (sprite loading). `bay-blubay` (4691 entities, 832 modules) at zoom 64:
11776x8576 px in 4 pieces, 14 s; at zoom 16, 1.3 s. `tests\test_picture.py` with the viewer
warm: 3.3 s.
