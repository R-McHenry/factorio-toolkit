"""The game's count at a stop, against the rule: a train is counted until no rail under it is in the block of the stop's rail.
Sampled four times a second while trains leave long and short bays of one or two blocks."""
import game, sys
sys.path.insert(0, '/home/user/work/networks/tree')
exec(open('t_longbay.py').read().split("LOOK = ")[0])            # the same tracks and trains
import importlib.util
spec = importlib.util.spec_from_file_location('g2', '/home/user/work/networks/tree/game.py'); g2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(g2)
g2.FOLDER = game.FOLDER; g2.HERE = '/home/user/work/guard'
R = g2.watch('''local o={} for _,s in pairs(game.surfaces) do if s.name:find("bay") then local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end)
 local A=s.find_entities_filtered{type="train-stop",position={1,-1},radius=1}[1]; local w=ts[1]; local rail=A.connected_rail; local inn=0; for _,r in pairs(w.get_rails()) do if r.is_rail_in_same_rail_block_as(rail) then inn=1 end end
 o[#o+1]=s.name..","..A.trains_count..","..inn end end return table.concat(o,"|")''', 40, 0.1)
rows = [(t, *x.split(',')) for t, o in R for x in o.split('|')]; bad = [r for r in rows if r[2] != r[3]]
flips = {n: next((t for t, m, c, i in rows if m == n and c == '0'), None) for n in {r[1] for r in rows}}
print(len(rows), 'samples; the count and the rule differ in', len(bad), bad[:12]); print('first counted 0 at tick', {k: v for k, v in sorted(flips.items())})
