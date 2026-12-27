"""The block that fights the tungsten worm and the plan that builds it from the start's end save:
python3.12 keystone/bench/vulc_worm_block.py  -> vulc_worm_block.fkp, vulc_worm_give.lua, vulc_worm_build.plan
96 gun turrets (6 x 16) on free ground x -128..-117, y -32..-1, beside the ground of the worm that owns the tungsten.
World cells: paste at @0,0."""
import os
H = os.path.dirname(os.path.abspath(__file__))
X0, Y0, COLS, ROWS, AP, AT = -128, -32, 6, 16, 6, 60
# a 2 x 2 entity is named by its lower right cell
cells = [(X0 + 1 + 2 * i, Y0 + 1 + 2 * j) for j in range(ROWS) for i in range(COLS)]
n = len(cells)
open(os.path.join(H, "vulc_worm_block.fkp"), "w").write("\n".join(
    ["fkp 3 worm_block", "area box %d,%d,%d,%d" % (X0, Y0, X0 + 2 * COLS - 1, Y0 + 2 * ROWS - 1)]
    + [f"e t{k} gun-turret {x},{y}" for k, (x, y) in enumerate(cells)]) + "\n")
TECHS = ["gun-turret", "military", "military-2", "military-science-pack"] + [f"physical-projectile-damage-{i}" for i in range(1, 6)] + [f"weapon-shooting-speed-{i}" for i in range(1, 5)]
open(os.path.join(H, "vulc_worm_give.lua"), "w").write(f"""-- written by vulc_worm_block.py. GIVEN (second shipment): home's studies below, and in the hub of the ship over
-- Vulcanus (flown there) {n} gun turrets and {n * AP} piercing magazines. Nothing else; nothing on the ground is touched.
local F = game.forces.player
for _, t in pairs({{{", ".join(f'"{t}"' for t in TECHS)}}}) do F.technologies[t].researched = true end
local hub for _, p in pairs(F.platforms) do hub = p.hub end
local main = hub.get_inventory(defines.inventory.hub_main)
for n, k in pairs({{["gun-turret"] = {n}, ["piercing-rounds-magazine"] = {n * AP}}}) do local got = main.insert{{name = n, count = k}} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
rcon.print("hub stocked; bullet +" .. F.get_ammo_damage_modifier("bullet") .. " turret +" .. F.get_turret_attack_modifier("gun-turret") .. " speed +" .. F.get_gun_speed_modifier("bullet"))
""")
carry = "\n".join(f"  carry piercing-rounds-magazine {AP} in @{x},{y} on vulcanus" for x, y in cells)
open(os.path.join(H, "vulc_worm_build.plan"), "w").write(f"""# written by vulc_worm_block.py: from the start's end save, the block is built and loaded by robots once the worm has gone by on the far side, before its next pass
from vend
on probe repeat 10s when time >= 1s do game --file vulc_worm_probe.lua
[
  game --file vulc_worm_give.lua
  request @-99,22 cargo-landing-pad gun-turret={n} piercing-rounds-magazine={n * AP} on vulcanus
  at {AT}m
  block: paste vulc_worm_block.fkp @0,0 ghosts on vulcanus
{carry}
  at 67m
  decon -128,-32,-117,-1 on vulcanus
  at 70m
  save vkill
]
end +13m
""")
