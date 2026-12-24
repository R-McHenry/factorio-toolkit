"""voyage.py MINUTES : samples both ships every few seconds into voyage.txt: hour, ship, where, distance, speed, rounds in the hold, in the guns, ghosts, hurt"""
import subprocess,sys,time,os
end=time.time()+60*float(sys.argv[1]); out=open(os.path.join(os.environ["TMP"],"voyage.txt"),"a")
LUA='''local r={} for _,p in pairs(game.forces.player.platforms) do if p.name~="lantern" then local s=p.surface local g,z,m=0,0,99 for _,e in pairs(s.find_entities_filtered{type="ammo-turret"}) do local c=e.get_inventory(defines.inventory.turret_ammo).get_item_count() g=g+c if c==0 then z=z+1 end m=math.min(m,c) end local h=p.hub.get_inventory(defines.inventory.hub_main) local c=p.space_connection r[#r+1]=string.format("%.3f %s %s %.3f v%d rounds %d guns %d empty %d ghosts %d free %d carbon %d plates %d",game.tick/216000,p.name,p.space_location and p.space_location.name or (c and c.name or "?"),p.distance or -1,p.speed*60,h.get_item_count("firearm-magazine"),g,z,#s.find_entities_filtered{name="entity-ghost"},h.count_empty_stacks(),h.get_item_count("carbon"),h.get_item_count("iron-plate")) end end rcon.print(table.concat(r,"\\n"))'''
while time.time()<end:
    r=subprocess.run([sys.executable,"-m","fk","game",LUA,"--sim","--folder","C:/fk/.game/spine-survey"],capture_output=True,text=True,creationflags=0x08000000)
    out.write(r.stdout.strip()+"\n"); out.flush(); time.sleep(2)
