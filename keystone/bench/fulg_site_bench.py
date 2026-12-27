"""The Fulgora base on its real ground, on the kickoff seed: fulg_site_bench.py setup | window MIN LABEL | cut | give | look
(game .game/fulg, fresh from `fk sim start --kickoff`; compile first: fulg_site_blocks.sh, fulg_site_make.py).
Given free: the whole base pasted at once, the ruins and rocks on its cells cleared (robots' work), the researches named
below and every recipe, 150 logistic robots into its ports, a platform over Fulgora (its hub made
unbreakable: a bare hub in orbit is broken by asteroids within two hours) asking for units, structures and packs
(five rockets of units, two of structures and one of packs a ten minutes asked: 48 an hour; the hold emptied each window), and nothing else: no power, no goods, no fluid."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/fulg"; ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode > 1: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout.strip()
def code(body):
    o = fk("game", "local s,F=game.planets.fulgora.surface,game.forces.player " + body, "--sim", "--folder", B)
    if "Cannot execute" in o: sys.exit(o[:600])
    return o
A = "{{-450,-260},{-101,235}}"
READ = ("local sn={} for k,v in pairs(defines.entity_status) do sn[v]=k end "
  "local st=F.get_item_production_statistics(s) local o={tick=game.tick,rockets=F.rockets_launched} "
  "for _,n in pairs{'scrap','holmium-ore','holmium-plate','electromagnetic-science-pack','processing-unit','low-density-structure','electromagnetic-plant','recycler','lightning-rod','accumulator','rocket-fuel','rocket-part','battery','solid-fuel'} do o['made_'..n]=st.get_input_count(n) o['used_'..n]=st.get_output_count(n) end "
  "for _,p in pairs(F.platforms) do local i=p.hub.get_inventory(defines.inventory.hub_main) for _,n in pairs{'processing-unit','low-density-structure','electromagnetic-science-pack'} do o['hub_'..n]=(o['hub_'..n] or 0)+i.get_item_count(n) end i.clear() end "
  "for _,c in pairs(s.find_entities_filtered{name='passive-provider-chest',area="+A+"}) do for _,q in pairs(c.get_inventory(1).get_contents()) do o['chest_'..q.name]=(o['chest_'..q.name] or 0)+q.count end end "
  "local n,e,full=0,0,0 for _,a in pairs(s.find_entities_filtered{name='accumulator',area="+A+"}) do n=n+1 e=e+a.energy end o.acc=n o.stored_MJ=math.floor(e/1e6) "
  "for _,m in pairs(s.find_entities_filtered{type={'assembling-machine','furnace','mining-drill','rocket-silo'},area="+A+"}) do local k='st_'..m.name:sub(1,7)..':'..(sn[m.status] or '?') o[k]=(o[k] or 0)+1 end "
  "local i=0 for _,m in pairs(s.find_entities_filtered{name='rocket-silo',area="+A+"}) do i=i+1 o['silo_'..i..'_units']=m.get_item_count('processing-unit') o['silo_'..i..'_parts']=m.products_finished end "
  "local d=0 for _,m in pairs(s.find_entities_filtered{name='big-mining-drill',area="+A+"}) do if m.status==defines.entity_status.working then d=d+1 end end o.drills=d "
  "o.corpses=#s.find_entities_filtered{type='corpse',area="+A+"} "
  "local p=s.find_entities_filtered{name='substation',area="+A+",limit=1}[1] local es=p.electric_network_statistics "
  "local tot=0 for name,_ in pairs(es.input_counts) do if name~='accumulator' then tot=tot+es.get_flow_count{name=name,category='input',precision_index=defines.flow_precision_index.ten_minutes,count=false}*60/1e6 end end o.drawMW=math.floor(tot*10)/10 "
  "local t={} for k,v in pairs(o) do t[#t+1]=k..'='..v end rcon.print(table.concat(t,' '))")
def read():
    return {k: float(v) for k, v in (x.split("=", 1) for x in code(READ).split())}
def window(label, minutes):
    a = read(); fk("sim", "run", f"{int(minutes * 60)}s", "--folder", B); b = read(); h = (b["tick"] - a["tick"]) / 216000
    per = lambda n: (b.get("made_" + n, 0) - a.get("made_" + n, 0)) / h
    hub = lambda n: b.get("hub_" + n, 0) / h
    print(f"--- {label} to {b['tick'] / 3600:.0f} min: packs in all {b.get('made_electromagnetic-science-pack', 0):.0f}, scrap in all {b.get('used_scrap', 0):.0f} | per hour: packs made {per('electromagnetic-science-pack'):.0f} ({per('electromagnetic-science-pack') / 60:.1f}/min), units {per('processing-unit'):.0f}, structures {per('low-density-structure'):.0f}, "
          f"plants {per('electromagnetic-plant'):.0f}, rockets {(b['rockets'] - a['rockets']) / h:.0f} | landed in the hold/h: units {hub('processing-unit'):.0f} structures {hub('low-density-structure'):.0f} packs {hub('electromagnetic-science-pack'):.0f}\n"
          f"    scrap {(b.get('used_scrap', 0) - a.get('used_scrap', 0)) / h / 60:.0f}/min | ore used {(b.get('used_holmium-ore', 0) - a.get('used_holmium-ore', 0)) / h / 60:.0f}/min | power drawn {b['drawMW']:.0f} MW, stored {b['stored_MJ']:.0f} of {b['acc'] * 5:.0f} MJ | corpses {b['corpses']:.0f} | drills working {b['drills']:.0f} | silos hold units {b.get('silo_1_units', 0):.0f}, {b.get('silo_2_units', 0):.0f}, made parts/h {(b.get('silo_1_parts', 0) - a.get('silo_1_parts', 0)) / h:.0f}, {(b.get('silo_2_parts', 0) - a.get('silo_2_parts', 0)) / h:.0f}\n"
          f"    chests: " + " ".join(f"{k[6:]}={int(v)}" for k, v in sorted(b.items()) if k.startswith("chest_")) + "\n    " + " ".join(f"{k[3:]}x{int(v)}" for k, v in sorted(b.items()) if k.startswith("st_")), flush=True)
step = sys.argv[1]
if step == "setup":
    fk("game", "local s=game.planets.fulgora.surface or game.planets.fulgora.create_surface() s.request_to_generate_chunks({-275,0},12) s.force_generate_chunk_requests() rcon.print('gen')", "--sim", "--folder", B) if False else None
    for c in ("-380,-150", "-200,-150", "-380,0", "-200,0", "-380,150", "-200,150", "-200,-60"):
        fk("game", f"local s=game.planets.fulgora.surface or game.planets.fulgora.create_surface() s.request_to_generate_chunks({{{c}}},3) s.force_generate_chunk_requests() rcon.print('gen')", "--sim", "--folder", B)
    # the ruins and rocks on the layout's cells: what robots would clear first
    sys.path.insert(0, ROOT)
    from fk.api import Catalog, read_layout
    cat = Catalog.load(); lay = read_layout(os.path.join(ROOT, ".game", "mod", "fulg_base.fkp"))
    cells = sorted({c[:2] for e in lay.entities.values() for c in lay.cells(cat, e)})
    cleared = 0
    for i in range(0, len(cells), 1500):
        t = ",".join(f"{{{x},{y}}}" for x, y in cells[i:i + 1500])
        cleared += int(code(f"local n=0 for _,c in pairs{{{t}}} do for _,e in pairs(s.find_entities_filtered{{area={{{{c[1]+0.05,c[2]+0.05}},{{c[1]+0.95,c[2]+0.95}}}},type={{'simple-entity','lightning-attractor','tree','simple-entity-with-owner'}}}}) do if e.force.name~='player' then e.destroy() n=n+1 end end end rcon.print(n)"))
    print("ruins and rocks cleared:", cleared)
    print(code("""for _,v in pairs(F.technologies) do v.researched=false end F.reset_technology_effects()
      for _,n in pairs({'logistics','logistics-2','fast-inserter','bulk-inserter','recycling','planet-discovery-fulgora','construction-robotics','logistic-robotics','space-platform-thruster'}) do if F.technologies[n] then F.technologies[n].researched=true end end
      for n,r in pairs(F.recipes) do r.enabled=true end rcon.print('research set')"""))
    print(fk("paste", os.path.join(ROOT, ".game/mod/fulg_base.fkp"), "@0,0", "on", "fulgora", "--sim", "--folder", B)[:600])
    print(code("""local n,r=0,0 for _,e in pairs(s.find_entities_filtered{name='roboport',area={{-450,-260},{-101,235}}}) do e.get_inventory(defines.inventory.roboport_robot).insert{name='logistic-robot',count=20} r=r+1 n=n+20 end
      local pf=F.create_space_platform{name='home',planet='fulgora',starter_pack='space-platform-starter-pack'} pf.apply_starter_pack() pf.hub.destructible=false
      local rp=pf.hub.get_requester_point() local sec=rp.add_section()
      for i,q in ipairs{{'processing-unit',1500},{'low-density-structure',400},{'electromagnetic-science-pack',1000}} do sec.set_slot(i,{value={type='item',name=q[1],quality='normal',comparator='='},min=q[2],max=q[2],import_from='fulgora'}) end
      local pads=#s.find_entities_filtered{name='cargo-landing-pad'} local gh=#s.find_entities_filtered{name='entity-ghost'}
      rcon.print('ports '..r..' robots '..n..' pads '..pads..' ghosts '..gh)"""))
elif step == "window": window(sys.argv[3], float(sys.argv[2]))
elif step in ("cut", "give"):
    # the holmium lane where it leaves the sorter: the piece taken up, kept in the save's storage, and put back as it was
    if step == "cut":
        print(code("local b=s.find_entities_filtered{position={-404.5,57.5}}[1] storage.cut={name=b.name,direction=b.direction,position=b.position,type=b.type=='underground-belt' and b.belt_to_ground_type or nil} rcon.print('cut '..b.name) b.destroy()"))
    else:
        print(code("local c=storage.cut s.create_entity{name=c.name,position=c.position,direction=c.direction,type=c.type,force=F} rcon.print('given '..c.name)"))
