"""The gate on the scrap, on the base's own ground: fulg_gate_bench.py  (game .game/fulg, fresh from `fk sim start --kickoff`,
base compiled by fulg_site_make.py). Given free besides fulg_site_bench.py setup: the chests filled to their stock by script
(what hours of running would do), nothing asking for cargo, and later the units chests emptied."""
import os, sys, subprocess
H = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(H, "fulg_site_bench.py")).read().split("step = sys.argv[1]")[0])
def bench(*a): print(subprocess.run([sys.executable, os.path.join(H, "fulg_site_bench.py"), *a], capture_output=True, text=True, env=ENV).stdout[-300:].strip(), flush=True)
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def state():
    return code("local o={} local st=F.get_item_production_statistics(s) "
      "local am=0 for _,r in pairs(s.find_entities_filtered{name='scrap',area={{-450,-60},{-180,150}}}) do am=am+r.amount end "
      "local c={} for _,n in pairs{'processing-unit','low-density-structure','electromagnetic-science-pack','electromagnetic-plant'} do local t=0 for _,ch in pairs(s.find_entities_filtered{name='passive-provider-chest',area={{-450,-260},{-101,235}}}) do t=t+ch.get_inventory(1).get_item_count(n) end c[#c+1]=t end "
      "local d=0 for _,m in pairs(s.find_entities_filtered{name='big-mining-drill'}) do if m.status==defines.entity_status.working then d=d+1 end end "
      "rcon.print(string.format('t %d min | chests units %d structures %d packs %d plants %d | drills working %d | ground %d | scrap sorted %d', math.floor(game.tick/3600), c[1],c[2],c[3],c[4], d, am, st.get_output_count('scrap')))")
def fill():
    # each export chest to its bar, the plants' chest to 80: what hours of running leave there
    return code("""local o={} for _,c in pairs(s.find_entities_filtered{name='passive-provider-chest',area={{-450,-260},{-101,235}}}) do
      local i=c.get_inventory(1) local x,y=c.position.x,c.position.y local item=nil
      if x>-384 and x<-374 then item=(y>89 and y<92) and 'processing-unit' or (y>94 and y<97) and 'low-density-structure' or (y>84 and y<87) and 'electromagnetic-science-pack' or nil end
      if item then i.insert{name=item,count=10000} o[#o+1]=item end
      if x<-200 and x>-280 and i.get_item_count('electromagnetic-plant')>0 then i.insert{name='electromagnetic-plant',count=80} o[#o+1]='plants' end end
    rcon.print('filled chests '..#o)""")
bench("setup")
code("for _,p in pairs(F.platforms) do p.destroy(0) end rcon.print('no platform')")
run(1200); print("running:      ", state(), flush=True)
print(fill())
run(120); print("filled, +2:   ", state(), flush=True)
run(600); print("shut, +12:    ", state(), flush=True)
run(1800); print("shut, +42:    ", state(), flush=True)
run(1200); print("shut, +62:    ", state(), flush=True)
code("for _,c in pairs(s.find_entities_filtered{name='passive-provider-chest',area={{-450,-260},{-101,235}}}) do local i=c.get_inventory(1) local f=i.get_contents() if #f>0 and f[1].name=='processing-unit' then i.remove{name='processing-unit',count=250} end end rcon.print('units drawn')")
for k in (1, 2, 5, 10, 20):
    run(60 if k < 3 else (180 if k == 5 else 300 if k == 10 else 600)); print(f"opened:       ", state(), flush=True)
