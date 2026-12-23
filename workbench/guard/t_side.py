"""What the guard costs a train that is switched to manual and back while it stands at its own station, being loaded:
its own body keeps the bay from being empty. Alone: the other two A stations are taken. Free: they are empty."""
import game, wire, rules
T = rules.G.T; game.clear(); C = {}
for g in ('plain', 'guard'):
    for k, tr in (('alone', (0, 1, 2)), ('free', (0,))):
        n = f'{g}-{k}#1'; game.build(T, n, tr, (999999, 999999)); C[n] = 1
        if g == 'guard': wire.booking(T, n, 'AB')
LOOK = f'''local N={{}} for k,v in pairs(defines.train_state) do N[v]=k end; local o={{}} for _,s in pairs(game.surfaces) do if s.name:find("#") then local ts=game.train_manager.get_trains{{surface=s.name}}; table.sort(ts,function(a,b) return a.id<b.id end); local c=ts[1].carriages[1].position; o[#o+1]=string.format("%-14s first train %s, at %.0f,%.0f (A0 is at x 25)",s.name,N[ts[1].state],c.x,c.y) end end rcon.print(table.concat(o,"\\n"))'''
game.play('5s'); print('before'); print(game.lua(LOOK))
game.lua('for _,s in pairs(game.surfaces) do if s.name:find("#") then local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); ts[1].manual_mode=true; ts[1].manual_mode=false end end rcon.print("ok")')
game.play('2m'); print('2 minutes after the switch'); print(game.lua(LOOK))
