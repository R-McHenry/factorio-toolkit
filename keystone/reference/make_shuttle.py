"""The last load's processing units and structures come from Fulgora. At hour 108 of the play from the kit every study is done and Ram loads, a hundred and ninety launches, and home's copper is out: 15,000 ore in the north, none elsewhere under a drill. A launch eats fifty processing units (forty copper each) and fifty structures. Fulgora's scrap yields 1,550 units and 780 structures an hour; its belt kept 300 and 150 and took the rest apart again. Now its chests keep them, and the freighter, with calcite home for the last time, goes to and fro.
Writes out/fulgora_store.fkp, out/cargo_shuttle.lua (home's), out/cargo_shuttlef.lua (Fulgora's). Home's own four makers of processing units stop of themselves: their hand waits while 230 lie in store."""
from base import *
import json
lim = lambda item, n: "connect_to_logistic_network=true logistic_condition='" + json.dumps({"comparator": "<", "constant": n, "first_signal": {"name": item, "type": "item"}}, separators=(",", ":")) + "'"
MODS = "items='" + json.dumps([{"id": {"name": "speed-module-2"}, "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(4)]}}], separators=(",", ":")) + "'"
ROUTE = "  game --file lua/route5.lua "
CLEAR = "vulcanus fulgora gleba guard glabs store chest round home2 home3 packs yardv".split()
BOTH = [*[f"  game --file out/cargo_yard2.lua hub=albatross trip=0 as={a}" for a in "own west lines".split()],
  "  game --file out/cargo_shuttle2.lua hub=albatross trip=even as=trip",
  ROUTE + "name=swallow home=firearm-magazine<200 nauvis:firearm-magazine>450 fulgora:low-density-structure>900,processing-unit>700",
  ROUTE + "name=albatross home=firearm-magazine<200 nauvis:firearm-magazine>450 fulgora:low-density-structure>900,processing-unit>700"]
SAIL = "nauvis:railgun-ammo>2800,rocket>12300,piercing-rounds-magazine>6000,ice>2300,space-platform-foundation>2400,rocket-turret>25,gun-turret>45,repair-pack>350,uranium-fuel-cell>30,carbon>200,calcite>200 fulgora:quiet>120,keeps aquilo:railgun-turret>13,quiet>120,keeps solar-system-edge:quiet>600"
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
  "]",
  # and at once what lay idle: Albatross had hung at 3,620 rockets for two hours with Ram's lists before hers, and held 1,600 units and 600 structures for Aquilo while home had none for a launch. Home takes them, Fulgora gives her the units again, she has its rocket fuel aboard; Ram asks for nothing for half an hour. And of Fulgora's copper, steel and plastic, all taken apart before, one machine makes three hundred structures an hour more
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700",
  "  game --file out/cargo_ram.lua hub=ram trip=0 as=raw", "  game --file out/cargo_ram.lua hub=ram trip=0 as=spares",
  "  request @38,157 cargo-landing-pad calcite=3000 carbon=300 low-density-structure=3000 processing-unit=3000",
  "  game --file out/cargo_shuttle.lua hub=albatross trip=aquilo as=trip",
  "  game --file out/cargo_shuttlef.lua pad=-4,-10 trip=tools as=fuel", "  game --file out/cargo_shuttlef.lua hub=swallow trip=carry as=fuel",
  "  paste out/fulgora_lds.fkp @0,0 ghosts on fulgora",
  ROUTE + "name=albatross home=rocket<700 nauvis:rocket>4500,firearm-magazine>1500,carbon>200 fulgora:processing-unit>1600,ice>110,carbon>200,thruster-fuel>10000 aquilo:processing-unit<50,quiet>60,ice>110,thruster-fuel>15000,or,rocket<700 gleba:quiet>60",
  ROUTE + "name=swallow home=firearm-magazine<600 nauvis:firearm-magazine>1600,assembling-machine-3>1,speed-module-2>7 fulgora:low-density-structure>1100,processing-unit>1100",
  "  at +30m", "  game --file out/cargo_ram.lua hub=ram trip=raw as=raw", "  at +20m", "  game --file out/cargo_ram.lua hub=ram trip=spares as=spares",
  "  game --file out/cargo_shuttle2.lua hub=swallow trip=even as=trip      # structures are the scarce half: 780 an hour to 1,550 units, and a launch takes as many of the one as of the other",
  ROUTE + "name=swallow home=firearm-magazine<600 nauvis:firearm-magazine>1200 fulgora:low-density-structure>900,processing-unit>700",
  "]",
  # her second load hung over home for an hour: the pad's 240 slots were full of six thousand white packs, ice and Aquilo's parts, and nothing leaves a pad that nobody asks for
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", "  at +1m", "  game --file lua/padtrash.lua 38,157 on=nauvis",
  "  request @38,157 cargo-landing-pad calcite=1500 carbon=300 low-density-structure=3000 processing-unit=3000",
  *[f"  game --file out/cargo_yard2.lua hub=swallow trip=0 as={a}" for a in "lime spares aquilo fuel".split()],
  ROUTE + "name=swallow home=firearm-magazine<300 nauvis:firearm-magazine>900 fulgora:low-density-structure>900,processing-unit>700",
  # home had no structure left to lift the freighter's iron with, and she would not go for structures without magazines: a round takes four hundred. And Albatross, done with Aquilo, flies the same round
  "  at +90m", *BOTH,
  "]",
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", *BOTH, "]",
  # both took 1,200 units first, and the structures of an hour went into those eight launches; home has two thousand units over. So structures alone, in smaller loads, and what home has no copper for: 5,600 plates and 12,000 cable for the last magazines and railgun rounds
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", "  paste out/fulgora_copper.fkp @0,0 ghosts on fulgora",
  *[f"  game --file out/cargo_shuttle3.lua hub={p} trip=late as=trip" for p in ("albatross", "swallow")],
  "  request @38,157 cargo-landing-pad calcite=1500 carbon=300 low-density-structure=3000 processing-unit=3000 copper-plate=6000 copper-cable=12000",
  *[ROUTE + f"name={p} home=firearm-magazine<200 nauvis:firearm-magazine>450 fulgora:low-density-structure>500" for p in ("albatross", "swallow")],
  "]",
  # Fulgora's silo sent fifty structures a rocket, for which it takes fifty (the lists' least load is a quarter of a rocket): five hundred an hour of eleven hundred went into launches, and its rocket fuel ran out. Whole rockets from now on, and one ship: Albatross without rockets shoots a thousand magazines a round. And Ram goes with six thousand piercing magazines: of 7,300 she had 2,134 left at the edge (`notes/ship.md`, ch2)
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700",
  "  game --file out/cargo_yard2.lua hub=albatross trip=0 as=trip", ROUTE + "name=albatross nauvis:firearm-magazine>9999",
  "  game --file out/cargo_shuttle4.lua hub=swallow trip=whole as=trip",
  ROUTE + "name=swallow home=firearm-magazine<30 nauvis:firearm-magazine>800 fulgora:low-density-structure>750",      # a round takes four hundred, and she set out with that and had none left at a third of the way
  "  game --file out/cargo_shuttle4.lua hub=swallow trip=iron as=own",
  "  game --file lua/route.lua name=ram " + SAIL,
  "]",
  # and eight hundred was a lock: 730 aboard, two and a half thousand plates asked for, and no structure at home to lift them with
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", ROUTE + "name=swallow home=firearm-magazine<30 nauvis:firearm-magazine>500 fulgora:low-density-structure>750", "]",
  # fifty launches to go at hour 121 and sixteen hundred units at home: nine hundred more by the freighter. And Gleba's store holds a thousand structures its silo never needs again: Albatross, idle with sixteen hundred magazines, fetches eight hundred for one rocket of units
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", "  request @38,157 cargo-landing-pad calcite=1500 carbon=300 low-density-structure=3000 copper-plate=6000 copper-cable=12000      # no units for forty minutes: the pad would take Albatross' back",
  "  game --file out/cargo_shuttle6.lua pad=-84,-278 trip=units as=trip", "  game --file out/cargo_shuttle5.lua hub=albatross trip=gleba as=trip",
  ROUTE + "name=albatross home=firearm-magazine<30 nauvis:processing-unit>250 gleba:low-density-structure>750",
  "  game --file out/cargo_shuttle7.lua hub=swallow trip=units as=home",
  "  at +40m", "  request @38,157 cargo-landing-pad calcite=1500 carbon=300 low-density-structure=3000 copper-plate=6000 copper-cable=12000 processing-unit=3000",
  "]",
  # Gleba's pad was gone, and the freighter hung at home without a magazine, a structure or anything to lift iron with. Two dozen launches are missing: Albatross goes from Gleba by Fulgora straight home with a thousand structures, and all of them are Ram's. She sails with 11,600 rockets: of 12,300 there were 678 left at the edge after an hour too many over Aquilo, which took 1,300
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", "  game --file out/cargo_shuttle8.lua hub=albatross trip=thousand as=trip",
  *[f"  game --file out/cargo_yard2.lua hub=swallow trip=0 as={a}" for a in ("own", "home")],
  ROUTE + "name=albatross fulgora:low-density-structure>950 nauvis:low-density-structure<50,quiet>60",
  "  game --file lua/route.lua name=ram " + SAIL.replace("12300", "11600"),
  "]",
  # a thousand structures aboard and she stood: her fuel valve opens at a hundred and fifty magazines, and she had none. Fulgora has iron on its belt
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", "  paste out/fulgora_iron.fkp @0,0 ghosts on fulgora",
  "  game --file out/cargo_shuttle9.lua hub=albatross trip=iron as=own",
  ROUTE + "name=albatross at=1 fulgora:low-density-structure>950,firearm-magazine>400 nauvis:low-density-structure<50,quiet>60",
  "]",
  # Ram's hold had six slots free and a silo sends nothing under ten: rounds and magazines are complete, so cable and copper go down to the pad and she asks for what the last eleven hundred rockets are pressed of
  "[ when research stellar-discovery-solar-system-edge and have calcite >= 700", "  game --file out/cargo_shuttle10.lua hub=ram trip=rockets as=raw",
  "  request @38,157 cargo-landing-pad calcite=1500 carbon=300 low-density-structure=3000 processing-unit=3000 copper-plate=9000 copper-cable=20000",
  "]"]
if __name__ == "__main__":
    open(os.path.join(OUT, "fulgora_store.fkp"), "w").write("\n".join(["fkp 3 fulgora_store",
      "e lds fast-inserter -66,-89 W use_filters=true filters='[{\"index\":1,\"name\":\"low-density-structure\",\"quality\":\"normal\",\"comparator\":\"=\"}]' " + lim("low-density-structure", 2300),
      "e pu fast-inserter -66,-91 W use_filters=true filters='[{\"index\":1,\"name\":\"processing-unit\",\"quality\":\"normal\",\"comparator\":\"=\"}]' " + lim("processing-unit", 4500),
      "e rf inserter -33,-76 " + lim("rocket-fuel", 1000), "e fuel assembling-machine-3 -33,-78 E recipe=rocket-fuel " + MODS]) + "\n")
    # the last cells of the belt before the recyclers
    open(os.path.join(OUT, "fulgora_lds.fkp"), "w").write("\n".join(["fkp 3 fulgora_lds",
      "e o medium-electric-pole -36,-78", "e p medium-electric-pole -32,-80", "e a fast-inserter -32,-82 W", "e b fast-inserter -32,-81 W",
      "e m assembling-machine-3 -30,-81 recipe=low-density-structure " + MODS,
      "e out fast-inserter -30,-79 N " + lim("low-density-structure", 2300), "e c passive-provider-chest -30,-78", "w 0 copper o p"]) + "\n")
    y = open(os.path.join(OUT, "cargo_yard.lua")).read(); T, F = "local TRIPS = {", "local FROM = {"
    def cut(planet, trips, frm=""):
        s = y.replace('local PLANET = "nauvis"', f'local PLANET = "{planet}"', 1); a = s.index(T); b = s.index("\n", a)
        return (s[:a] + T + trips + "}" + s[b:]).replace(F, F + frm, 1)
    open(os.path.join(OUT, "cargo_shuttle.lua"), "w").write(cut("nauvis", '["parts"] = {["low-density-structure"] = 2400, ["processing-unit"] = 2400}, ["aquilo"] = {["processing-unit"] = 1700}', '["low-density-structure"] = "fulgora", ["processing-unit"] = "fulgora", '))
    open(os.path.join(OUT, "cargo_shuttle2.lua"), "w").write(cut("nauvis", '["even"] = {["low-density-structure"] = 2400, ["processing-unit"] = 1200}', '["low-density-structure"] = "fulgora", ["processing-unit"] = "fulgora", '))
    open(os.path.join(OUT, "cargo_shuttle3.lua"), "w").write(cut("nauvis", '["late"] = {["low-density-structure"] = 2400, ["copper-plate"] = 3000, ["copper-cable"] = 6000}', '["low-density-structure"] = "fulgora", ["copper-plate"] = "fulgora", ["copper-cable"] = "fulgora", '))
    open(os.path.join(OUT, "fulgora_copper.fkp"), "w").write("\n".join(["fkp 3 fulgora_copper"] + [q for x, item, n in ((-36, "copper-plate", 4500), (-35, "copper-cable", 9000)) for q in (
      f"e i{-x} fast-inserter {x},-80 N use_filters=true filters='[{{\"index\":1,\"name\":\"{item}\",\"quality\":\"normal\",\"comparator\":\"=\"}}]' " + lim(item, n), f"e c{-x} passive-provider-chest {x},-79")]) + "\n")
    w = cut("nauvis", '["whole"] = {["low-density-structure"] = 2400, ["copper-plate"] = 3000, ["copper-cable"] = 8000}, ["iron"] = {["iron-plate"] = 3000}', '["low-density-structure"] = "fulgora", ["copper-plate"] = "fulgora", ["copper-cable"] = "fulgora", ')
    a = w.index("f.import_from, f.minimum_delivery_count = "); b = w.index("\n", a); w = w[:a] + 'f.import_from, f.minimum_delivery_count = FROM[item] or "nauvis", math.min(whole, count)' + w[b:]
    open(os.path.join(OUT, "cargo_shuttle4.lua"), "w").write(w)
    open(os.path.join(OUT, "fulgora_iron.fkp"), "w").write("fkp 3 fulgora_iron\ne i fast-inserter -59,-80 N use_filters=true filters='[{\"index\":1,\"name\":\"iron-plate\",\"quality\":\"normal\",\"comparator\":\"=\"}]' " + lim("iron-plate", 4500) + "\ne c passive-provider-chest -59,-79\n")
    full = lambda w: (lambda a: w[:a] + 'f.import_from, f.minimum_delivery_count = FROM[item] or "nauvis", math.min(whole, count)' + w[w.index("\n", a):])(w.index("f.import_from, f.minimum_delivery_count = "))
    for n, planet, trips, frm in ((5, "nauvis", '["gleba"] = {["low-density-structure"] = 800, ["processing-unit"] = 300}', '["low-density-structure"] = "gleba", '), (6, "gleba", '["units"] = {["processing-unit"] = 300}', ""), (7, "nauvis", '["units"] = {["processing-unit"] = 900}', '["processing-unit"] = "fulgora", '), (8, "nauvis", '["thousand"] = {["low-density-structure"] = 1200}', '["low-density-structure"] = "fulgora", '), (9, "nauvis", '["iron"] = {["iron-plate"] = 2000}', '["iron-plate"] = "fulgora", '), (10, "nauvis", '["rockets"] = {["iron-plate"] = 1500, ["explosives"] = 500}', "")):
        open(os.path.join(OUT, f"cargo_shuttle{n}.lua"), "w").write(full(cut(planet, trips, frm)))
    open(os.path.join(OUT, "cargo_shuttlef.lua"), "w").write(cut("fulgora", '["fuel"] = {["rocket-fuel"] = 400, ["assembling-machine-3"] = 1, ["speed-module-2"] = 4}, ["tools"] = {["rocket-fuel"] = 900, ["assembling-machine-3"] = 2, ["speed-module-2"] = 8, ["fast-inserter"] = 3, ["medium-electric-pole"] = 1, ["passive-provider-chest"] = 1}, ["carry"] = {["assembling-machine-3"] = 2, ["speed-module-2"] = 8, ["fast-inserter"] = 3}'))
