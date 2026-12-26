"""The last load's processing units and structures come from Fulgora. At hour 108 of the play from the kit every study is done and Ram loads, a hundred and ninety launches, and home's copper is out: 15,000 ore in the north, none elsewhere under a drill. A launch eats fifty processing units (forty copper each) and fifty structures. Fulgora's scrap yields 1,550 units and 780 structures an hour; its belt kept 300 and 150 and took the rest apart again. Now its chests keep them, and the freighter, with calcite home for the last time, goes to and fro.
Writes out/fulgora_store.fkp, out/cargo_shuttle.lua (home's), out/cargo_shuttlef.lua (Fulgora's). Home's own four makers of processing units stop of themselves: their hand waits while 230 lie in store."""
from base import *
import json
lim = lambda item, n: "connect_to_logistic_network=true logistic_condition='" + json.dumps({"comparator": "<", "constant": n, "first_signal": {"name": item, "type": "item"}}, separators=(",", ":")) + "'"
MODS = "items='" + json.dumps([{"id": {"name": "speed-module-2"}, "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(4)]}}], separators=(",", ":")) + "'"
ROUTE = "  game --file lua/route5.lua "
CLEAR = "vulcanus fulgora gleba guard glabs store chest round home2 home3 packs yardv".split()
PLAN = ["[ # nothing left to study: Fulgora keeps what it took apart, and Albatross takes Aquilo the units for its silo, thirty-four railguns are thirty-four launches (make_shuttle.py)",
  "  when research stellar-discovery-solar-system-edge",
  "  game --file out/cargo_fulgora.lua pad=-4,-10 trip=0",
  "  game --file out/cargo_shuttlef.lua pad=-4,-10 trip=fuel as=fuel",
  "  paste out/fulgora_store.fkp @0,0 ghosts force on fulgora",
  *[f"  game --file out/cargo_yard2.lua hub=albatross trip=0 as={a}" for a in ("trip", "home4", "guns")],
  ROUTE + "name=albatross home=rocket<1500 nauvis:rocket>5000,firearm-magazine>1500,carbon>200 fulgora:keeps,ice>110,carbon>200,thruster-fuel>10000 aquilo:processing-unit<50,quiet>60,ice>110,thruster-fuel>15000,or,rocket<1500 gleba:quiet>60",
  "]",
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 800      # the freighter is home with the last calcite",
  *[f"  game --file out/cargo_yard2.lua hub=swallow trip=0 as={a}" for a in CLEAR],
  "  game --file out/cargo_shuttlef.lua hub=swallow trip=fuel as=fuel",
  "  game --file out/cargo_shuttle.lua hub=swallow trip=parts as=trip",
  ROUTE + "name=swallow home=firearm-magazine<600 nauvis:firearm-magazine>1600,rocket-fuel>300 fulgora:low-density-structure>1100,processing-unit>1100",
  "  at +50m      # Albatross is gone by then: the pad would take what she has for Aquilo",
  "  request @38,157 cargo-landing-pad calcite=3000 carbon=300 low-density-structure=3000 processing-unit=3000",
  "]"]
if __name__ == "__main__":
    open(os.path.join(OUT, "fulgora_store.fkp"), "w").write("\n".join(["fkp 3 fulgora_store",
      "e lds fast-inserter -66,-89 W use_filters=true filters='[{\"index\":1,\"name\":\"low-density-structure\",\"quality\":\"normal\",\"comparator\":\"=\"}]' " + lim("low-density-structure", 2300),
      "e pu fast-inserter -66,-91 W use_filters=true filters='[{\"index\":1,\"name\":\"processing-unit\",\"quality\":\"normal\",\"comparator\":\"=\"}]' " + lim("processing-unit", 4500),
      "e rf inserter -33,-76 " + lim("rocket-fuel", 1000), "e fuel assembling-machine-3 -33,-78 E recipe=rocket-fuel " + MODS]) + "\n")
    y = open(os.path.join(OUT, "cargo_yard.lua")).read(); T, F = "local TRIPS = {", "local FROM = {"
    def cut(planet, trips, frm=""):
        s = y.replace('local PLANET = "nauvis"', f'local PLANET = "{planet}"', 1); a = s.index(T); b = s.index("\n", a)
        return (s[:a] + T + trips + "}" + s[b:]).replace(F, F + frm, 1)
    open(os.path.join(OUT, "cargo_shuttle.lua"), "w").write(cut("nauvis", '["parts"] = {["low-density-structure"] = 2400, ["processing-unit"] = 2400}', '["low-density-structure"] = "fulgora", ["processing-unit"] = "fulgora", '))
    open(os.path.join(OUT, "cargo_shuttlef.lua"), "w").write(cut("fulgora", '["fuel"] = {["rocket-fuel"] = 400, ["assembling-machine-3"] = 1, ["speed-module-2"] = 4}'))
