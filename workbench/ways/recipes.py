import json
from g import lua
print(lua('''local R={} for n,r in pairs(prototypes.recipe) do if not r.parameter then local cats={} local ok,ac=pcall(function() return r.categories end) if ok and ac then cats={} for k,v in pairs(ac) do cats[#cats+1]=type(v)=="string" and v or k end end
 R[n]={i=r.ingredients,o=r.products,t=r.energy,cats=cats,hidden=r.hidden,prod=r.allowed_effects and r.allowed_effects.productivity,qual=r.allowed_effects and r.allowed_effects.quality,speed=r.allowed_effects and r.allowed_effects.speed,sc=r.surface_conditions and #r.surface_conditions or 0,en=r.enabled} end end helpers.write_file("recipes.json",helpers.table_to_json(R)) rcon.print("ok")'''))
import shutil, glob; shutil.copy(glob.glob('gamefolder/**/recipes.json', recursive=True)[0], 'recipes.json'); R = json.load(open('recipes.json'))
for n in ('scrap-recycling', 'electromagnetic-plant-recycling', 'uranium-processing', 'electronic-circuit', 'kovarex-enrichment-process', 'biter-egg'): print(n, json.dumps(R[n])[:900])
print(sorted({k for r in R.values() for o in (r['o'] or []) for k in o}))
