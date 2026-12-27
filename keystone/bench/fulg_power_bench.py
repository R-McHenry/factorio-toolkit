"""Lightning power on Fulgora, measured: fulg_power_bench.py setup|run MW_ROD MW_COLL [SECONDS]  (game .game/fulg).
Two arrays of 4 x 3 segments (keystone/blocks/fulg_power.fk), each with one load that asks MW and counts what it gets."""
import os, sys, re
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
A = {"rodpower": (860, -145), "power": (944, -145)}
def code(body): return fk("game", "local s,F=game.planets.fulgora.surface,game.forces.player " + body, "--sim", "--folder", B).strip()
def read():
    o = code("local o={game.tick} for _,q in pairs{{860,-145},{944,-145}} do local p=s.find_entities_filtered{name='substation',position={q[1]+9,q[2]+9}}[1] "
             "o[#o+1]=p.electric_network_statistics.get_input_count('beacon') "
             "local c,f=0,0 for _,a in pairs(s.find_entities_filtered{name='accumulator',area={{q[1],q[2]},{q[1]+72,q[2]+54}}}) do c=c+1 f=f+a.energy end o[#o+1]=c o[#o+1]=f end rcon.print(table.concat(o,' '))")
    return [float(x) for x in o.split()]
step = sys.argv[1]
if step == "setup":
    for kind, (x, y) in A.items():
        code(f"for _,e in pairs(s.find_entities_filtered{{area={{{{{x-2},{y-2}}},{{{x+74},{y+56}}}}}}}) do e.destroy() end rcon.print('ok')")
        for i in range(4):
            for j in range(3):
                fk("paste", os.path.abspath(f".game/mod/fulg-{kind}-1.fkp"), f"@{x+18*i},{y+18*j}", "on", "fulgora", "--sim", "--folder", B)
        print(code(f"""local n=0 for i=0,3 do for j=0,2 do local a=s.find_entities_filtered{{name='substation',position={{{x}+18*i+9,{y}+18*j+9}}}}[1]
          for _,q in pairs{{{{1,0}},{{0,1}}}} do local b=s.find_entities_filtered{{name='substation',position={{{x}+18*(i+q[1])+9,{y}+18*(j+q[2])+9}}}}[1]
            if b then a.get_wire_connector(defines.wire_connector_id.pole_copper,true).connect_to(b.get_wire_connector(defines.wire_connector_id.pole_copper,true)) n=n+1 end end end end
          for _,e in pairs(s.find_entities_filtered{{name='accumulator',position={{{x}+1,{y}+1}}}}) do e.destroy() end
          local l=s.create_entity{{name='electric-energy-interface',position={{{x}+1,{y}+1}},force=F}} l.power_production=0 l.electric_buffer_size=1e6 l.power_usage=0 rcon.print('wires '..n)"""))
elif step == "run":
    mw = [float(sys.argv[2]), float(sys.argv[3])]; sec = int(sys.argv[4]) if len(sys.argv) > 4 else 1800
    for (kind, (x, y)), m in zip(A.items(), mw):
        n = round(m / 0.48)     # a beacon draws 480 kW all the time, at an ordinary consumer's priority
        print(code(f"""for _,e in pairs(s.find_entities_filtered{{area={{{{{x-1},{y+55}}},{{{x+74},{y+108}}}}}}}) do e.destroy() end
          local n=0 local prev={{}} for j=0,2 do for i=0,3 do if n<{n} then local X,Y={x}+18*i,{y}+54+18*j
            local p=s.create_entity{{name='substation',position={{X+9,Y+9}},force=F}} p.destructible=false
            local q=s.find_entities_filtered{{name='substation',position={{X+9,Y-9}}}}[1]
            if q then p.get_wire_connector(defines.wire_connector_id.pole_copper,true).connect_to(q.get_wire_connector(defines.wire_connector_id.pole_copper,true)) end
            for a=0,5 do for b=0,5 do if n<{n} and not((a==2 or a==3) and (b==2 or b==3)) then
              local e=s.create_entity{{name='beacon',position={{X+3*a+1.5,Y+3*b+1.5}},force=F}} if e then n=n+1 e.destructible=false end end end end end end end
          rcon.print('beacons '..n)"""))
    run(360); a = read(); run(sec); b = read(); t = (b[0] - a[0]) / 60
    for k, (kind, m) in enumerate(zip(A, mw)):
        got = (b[1 + 3 * k] - a[1 + 3 * k]) / t / 1e6
        print(f"{kind}: asked {m:.0f} MW, got {got:.1f} MW over {t:.0f} s ({b[2 + 3 * k]:.0f} accumulators, 24 attractors, {b[3 + 3 * k] / 1e6:.0f} MJ stored now)", flush=True)
