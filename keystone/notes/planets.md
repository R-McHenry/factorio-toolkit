# The planets, from Spine's works put down whole and free (24 December)

Bench `planets`: our own map's planets, everything researched but the endless productivity, demolishers and nests taken away, what requester chests ask for served from nothing each minute (`lua/serve.lua`).
Files are Spine's, read from `spine/out/`; nothing there was changed. How: `lua/planet.lua`, `lua/serve.lua`, `lua/jolt.lua`, `lab/lifts.py` for launches. Landing and fighting were not tried here.

| planet | packs a minute | what holds it back | launches for its pieces | what our plan needs |
|---|---|---|---|---|
| Vulcanus | **36**, steady for 35 minutes, by itself from the first minute | its one pack foundry; all else backs up. With speed modules in it and the drills 42: the hands that feed it | 18, and the silo's parts | 9,000 at most in some 9 hours: **36 is enough** |
| Fulgora | **17** over 50 minutes, after 40 of starting | not looked into | 24, and the silo's parts | 4,250 with biolabs: **enough, with little to spare** |
| Aquilo | **4** as drawn; **24 with brine to spare** | lithium: one well gives 1 brine a second, 6 lithium a minute. Then its four pack plants | 31, and concrete, floor and the silo's parts | 2,750 with biolabs, beside some 5,000 lithium for Ram's quantum processors: **not enough as drawn** |
| Gleba | **37** over 50 minutes, 1,350 in the first 66 with the start | nothing stands still but the breeders, which wait on the count | not counted | 8,150 with biolabs: **enough**; from seeds, five eggs a breeder and warm towers (`lab/gleba.sh`) |

## Aquilo is the narrow place
- **Brine.** Three wells near the works, 2.5 a second in all. The next field (seven wells, 12 a second) lies 480 cells north over open ocean, and others are further. So the near wells have to work harder:
  two speed-2 modules and four beacons at a pumpjack make it 3.4 times as fast (measured on Nauvis), speed-3 five times. That is 8.4 and 12.4 a second, 50 and 74 lithium a minute.
- **Power.** The works carry themselves on 23 MW after a cold start with 10 MW from outside for a quarter of an hour (Spine starts them in stages on sunlight instead). 16 speed modules more and they went dark for good:
  the melters slow, the steam stops, nothing starts again. **No module or beacon there before a stronger source**: a nuclear reactor carried in, or later the fusion plant, whose own research needs these packs.
- Pieces of its floor are laid twice (ice platform, then concrete); a paste over ocean is refused until they lie.

## Fulgora
A finished rocket stood in its silo by itself. Superconductor backs up (1,150 made while packs ran), so what Ram and the quantum plants take is there.
