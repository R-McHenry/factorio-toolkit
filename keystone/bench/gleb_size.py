"""The sizing of one Gleba segment (one pack biochamber, 45 packs a minute): python3.12 keystone/bench/gleb_size.py
Recipes from the game's data; biochamber speed 2 and +50 % products (catalysts excepted), 0.25 nutrients a second at work."""
import math
P = 1.5
def chambers(crafts, t): return crafts * t / 2 / 60
packs = 45.0; fiber = 15.0; rocket_fuel = 6.5; bioflux_home = 10.0
pc = packs / P                                   # pack crafts: one bioflux and one egg each
eggs = pc; ec = eggs / (2.5 - 1)                 # egg crafts: 1 egg in, 2.5 out, 30 nutrients, 60 water
rf = rocket_fuel / P                             # 2 bioflux, 30 jelly, 30 water
cf = fiber / P; carbon = cf                      # 10 mash, 1 carbon
cc = carbon / P                                  # burnt spoilage: 6 spoilage, 12 s
rows = {"pack": chambers(pc, 4), "egg": chambers(ec, 15), "rocket fuel": chambers(rf, 10), "carbon fiber": chambers(cf, 5), "carbon": chambers(cc, 12)}
upkeep = 8 * 15                                   # some eight chambers at work
nut = ec * 30 + upkeep; nc = nut / (40 * P); rows["nutrients from bioflux"] = chambers(nc, 2)
flux = pc + nc * 5 + rf * 2 + bioflux_home; bc = flux / (4 * P); rows["bioflux"] = chambers(bc, 6)
mash = bc * 15 + cf * 10; jelly = bc * 12 + rf * 30
yum = mash / (2 * P); nutj = jelly / (4 * P)
rows["yumako processing"] = chambers(yum, 1); rows["jellynut processing"] = chambers(nutj, 1)
for k, v in rows.items(): print(f"{k:24s} {v:5.2f} chambers -> {math.ceil(v - 1e-9)}")
print(f"eggs {eggs:.0f}/min net, nutrients {nut:.0f}/min, bioflux {flux:.0f}/min, mash {mash:.0f}/min, jelly {jelly:.0f}/min")
print(f"yumako {yum:.0f}/min, jellynut {nutj:.0f}/min, water {ec * 60 + rf * 30:.0f}/min, chambers {sum(math.ceil(v - 1e-9) for v in rows.values())}")
seeds = (yum + nutj) * .02 * P; print(f"seeds back {seeds:.1f}/min, replanting takes {(yum + nutj) / 50:.1f}/min")
r = packs / 1000 + fiber / 500 + bioflux_home / 1000; print(f"rockets {r * 60:.1f}/h, rocket parts {r * 50:.2f}/min")
for age in (10, 20, 30, 40): f = 1 - age / 60; print(f"age {age} min: fresh {f:.0%}, made per used {1 / f:.2f}, 12,000 used = {12000 / f:,.0f} made, {12000 / f / packs / 60:.1f} h at {packs:.0f}/min")
