"""The price of every machine, module and beacon of every quality at one stage: prices-STAGE.json, 'name|quality' -> raw items."""
import sys, json, time
from cost import *
name = sys.argv[1]; H = float(sys.argv[2]) if len(sys.argv) > 2 else 10; t = time.time(); s = Stage(name, *STAGES[name], H=H); s.settle(6); out = {}
for g in [f'{k}-module{t}' for k in ('speed', 'productivity', 'efficiency') for t in ('', '-2', '-3')] + ['beacon', 'electromagnetic-plant', 'assembling-machine-2', 'assembling-machine-3', 'foundry', 'biochamber', 'chemical-plant', 'cryogenic-plant', 'electric-furnace', 'iron-plate', 'copper-cable', 'electronic-circuit', 'advanced-circuit', 'plastic-bar', 'copper-plate', 'steel-plate', 'holmium-plate']:
    for q in QS:
        o = s.one(g, q)
        if o: out[f'{g}|{q}'] = round(o[0], 4)
for g in RC and sorted({k for k, _ in s.row}):
    if f'{g}|normal' not in out and any(g == i['name'] for r in ('electronic-circuit', 'processing-unit', 'low-density-structure', 'casting-low-density-structure', 'rocket-fuel', 'rocket-fuel-from-jelly', 'ammonia-rocket-fuel', 'automation-science-pack', 'logistic-science-pack', 'military-science-pack', 'chemical-science-pack', 'production-science-pack', 'utility-science-pack', 'metallurgic-science-pack', 'electromagnetic-science-pack', 'agricultural-science-pack', 'cryogenic-science-pack') for i in RC[r]['i']): out[f'{g}|normal'] = round(s.one(g, 'normal')[0], 5)
json.dump(out, open(f'prices-{name}.json' if H == 10 else f'prices-{name}-{H:g}.json', 'w'), indent=0); print(name, len(out), 'prices', round(time.time() - t), 's', 'moved', round(s.move, 4))
