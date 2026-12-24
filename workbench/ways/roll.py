"""Real production: what quality comes out, how much productivity gives, where its cap is, what a recycler returns, what power is drawn."""
import json, sys, time, collections
from g import lua, play
from rules import *
S = f'r{int(time.time())}'
def arm(name, n, machine, mq, recipe, rq, mods, feeds, y0, prod=None, seen=None):
    """n copies on a surface of its own, fed and emptied by legendary bulk inserters."""
    m = R['machines'][machine]; w, h = m['w'], m['h']; ox = .5 if w % 2 else 0; oy = .5 if h % 2 else 0; rec = f'e.set_recipe("{recipe}","{rq}")' if recipe else ''
    f = ';'.join(f'c.set_infinity_container_filter({i+1},{{name="{a}",quality="{q}",count=800,mode="at-least",index={i+1}}})' for i, (a, q) in enumerate(feeds)); ms = ','.join(f'{{"{a}","{b}"}}' for a, b in mods)
    return lua(f'''local s=game.create_surface("{S}{name}",{{width=1200,height=1200}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{0,0}},8); s.force_generate_chunk_requests(); local bad=0
{f'game.forces.player.recipes["{recipe}"].productivity_bonus={prod}' if prod is not None else ''}
for i=0,{n}-1 do local X,Y=(i%20)*20-200,math.floor(i/20)*20-100; local e=s.create_entity{{name="{machine}",position={{X+{ox},Y+{oy}}},force="player",quality="{mq}"}}; {rec}
 for _,q in ipairs{{{ms}}} do if e.get_module_inventory().insert{{name=q[1],quality=q[2],count=1}}==0 then bad=bad+1 end end
 local L=X-math.floor({w}/2) local T=X-math.floor({w}/2)+{w}
 for k=0,1 do local c=s.create_entity{{name="infinity-chest",position={{L-1.5,Y+k-0.5}},force="player"}}; {f}; local a=s.create_entity{{name="bulk-inserter",position={{L-0.5,Y+k-0.5}},direction=defines.direction.west,force="player",quality="legendary"}}; if not a then bad=bad+1 end
  local b=s.create_entity{{name="bulk-inserter",position={{T+0.5,Y+k-0.5}},direction=defines.direction.west,force="player",quality="legendary"}}; local v=s.create_entity{{name="infinity-chest",position={{T+1.5,Y+k-0.5}},force="player"}}; v.remove_unfiltered_items=true; if not(b and v) then bad=bad+1 end end
 s.create_entity{{name="substation",position={{X+9,Y+8}},force="player",quality="legendary"}}; local z=s.create_entity{{name="electric-energy-interface",position={{X+5,Y+8}},force="player"}}; z.electric_buffer_size=1e12; z.power_production=1e10; z.energy=1e12 end rcon.print("{name} bad "..bad)''')
def stats(name):
    o = lua(f'''local s=game.surfaces["{S}{name}"]; local st=game.forces.player.get_item_production_statistics(s); local o={{}}; for q,_ in pairs(prototypes.quality) do for n,_ in pairs(prototypes.item) do end end
for _,q in ipairs{{"normal","uncommon","rare","epic","legendary"}} do for _,n in ipairs{{"iron-gear-wheel","electronic-circuit","processing-unit","iron-plate","copper-cable","advanced-circuit","electromagnetic-plant","holmium-plate","steel-plate","refined-concrete","copper-plate"}} do local a=st.get_input_count{{name=n,quality=q}} local b=st.get_output_count{{name=n,quality=q}} if a+b>0 then o[#o+1]=n.."|"..q.."|"..a.."|"..b end end end
local c=0 for _,e in pairs(s.find_entities_filtered{{type={{"assembling-machine","furnace"}}}}) do c=c+(e.products_finished or 0) end o[#o+1]="crafts|-|"..c.."|0"; rcon.print(table.concat(o,"\\n"))'''); return {(a, b): (int(c), int(d)) for a, b, c, d in (l.split('|') for l in o.split('\n'))}
def spread(st, item):
    v = [st.get((item, q), (0, 0))[0] for q in QS]; return v, [round(x / max(1, sum(v)), 5) for x in v]
if __name__ == '__main__':
    print(lua('local f=game.forces.player f.research_all_technologies() local o={} for _,q in ipairs{"uncommon","rare","epic","legendary"} do f.unlock_quality(q) o[#o+1]=q..tostring(f.is_quality_unlocked(q)) end for _,r in pairs(f.recipes) do if r.productivity_bonus>0 then o[#o+1]=r.name.."="..r.productivity_bonus end end rcon.print(table.concat(o," "))'))
    Q3L = ('quality-module-3', 'legendary'); P3L = ('productivity-module-3', 'legendary')
    print(arm('gear', 120, 'assembling-machine-3', 'legendary', 'iron-gear-wheel', 'normal', [Q3L] * 4, [('iron-plate', 'normal')], 0))
    print(arm('gearrare', 120, 'assembling-machine-3', 'legendary', 'iron-gear-wheel', 'rare', [Q3L] * 4, [('iron-plate', 'rare')], 0))
    print(arm('em', 120, 'electromagnetic-plant', 'legendary', 'electronic-circuit', 'normal', [Q3L] * 5, [('iron-plate', 'normal'), ('copper-cable', 'normal')], 0))
    print(arm('cap', 40, 'electromagnetic-plant', 'legendary', 'advanced-circuit', 'normal', [P3L] * 5, [('electronic-circuit', 'normal'), ('plastic-bar', 'normal'), ('copper-cable', 'normal')], 0, prod=2))
    print(arm('recycle', 120, 'recycler', 'legendary', None, 'normal', [Q3L] * 4, [('iron-gear-wheel', 'normal')], 0))
    play('5s'); a = {k: stats(k) for k in ('gear', 'gearrare', 'em', 'cap', 'recycle')}; t = time.time(); play('4m'); print('played', round(time.time() - t), 's'); b = {k: stats(k) for k in a}
    json.dump({k: {'|'.join(x): v for x, v in d.items()} for k, d in b.items()}, open('roll.json', 'w'))
    for k, it, p in (('gear', 'iron-gear-wheel', .25), ('gearrare', 'iron-gear-wheel', .25), ('em', 'electronic-circuit', .3125), ('recycle', 'iron-plate', .25)): print(k, *spread(b[k], it), 'expected', [round(x, 5) for x in (1 - p, p * .9, p * .09, p * .009, p * .001)])
    for k in b: print(k, 'crafts', b[k][('crafts', '-')][0], {x: v for x, v in b[k].items() if x[0] != 'crafts' and x[1] == 'normal'})
    import math
    for k, it, p in (('gear', 'iron-gear-wheel', .25), ('em', 'electronic-circuit', .3125), ('recycle', 'iron-plate', .25)):
        v, _ = spread(b[k], it); n = sum(v); e = [n * x for x in (1 - p, p * .9, p * .09, p * .009, p * .001)]; print(k, n, 'items, chi2 (4 free)', round(sum((x - y) ** 2 / y for x, y in zip(v, e)), 2))
    c0, c1 = a['cap'], b['cap']; print('cap: products a craft', (c1['advanced-circuit', 'normal'][0] - c0['advanced-circuit', 'normal'][0]) / ((c1['electronic-circuit', 'normal'][1] - c0['electronic-circuit', 'normal'][1]) / 2))
    g = b['recycle']; tot = sum(g.get(('iron-plate', q), (0, 0))[0] for q in QS); print('recycler: plates out of a gear', tot / g['iron-gear-wheel', 'normal'][1], '(2 went in)')
    g0, g1 = a['em'], b['em']; tot = lambda d: sum(d.get(('electronic-circuit', q), (0, 0))[0] for q in QS); print('em: circuits a craft', (tot(g1) - tot(g0)) / (g1['iron-plate', 'normal'][1] - g0['iron-plate', 'normal'][1]))
