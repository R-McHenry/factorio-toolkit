"""The scrap mine on Fulgora on a field laid free: fulg_mine_bench.py  (game .game/fulg; compile mine 1 and 3 first)."""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
X, Y = 1040, 10
def code(body): return fk("game", "local s,F=game.planets.fulgora.surface,game.forces.player " + body, "--sim", "--folder", B).strip()
def paste(n): print(fk("paste", os.path.abspath(f".game/mod/fulg-mine-{n}.fkp"), f"@{X},{Y}", "on", "fulgora", "--sim", "--folder", B)[-120:].strip())
def stat():
    d = {}
    for t in lua("stat", "empty").split():
        a, b = t.split("=", 1); d[a] = float(b)
    return d
def window(label, minutes):
    a = stat(); run(int(minutes * 60)); b = stat(); m = (b["tick"] - a["tick"]) / 3600
    mined = code(f"local t=0 for _,e in pairs(s.find_entities_filtered{{name='scrap',area={{{{{X-5},{Y-5}}},{{{X+25},{Y+16}}}}}}}) do t=t+e.amount end rcon.print(t)")
    print(f"--- {label}: delivered {b.get('got.scrap', 0) / m:.0f}/min, ground left {mined} | " + " ".join(f"{k[3:]}x{int(v)}" for k, v in b.items() if k.startswith("st.big")), flush=True)
print(code(f"""for _,e in pairs(s.find_entities_filtered{{area={{{{{X-12},{Y-6}}},{{{X+26},{Y+18}}}}}}}) do e.destroy() end
 local t={{}} for x={X-12},{X+26} do for y={Y-6},{Y+18} do t[#t+1]={{name='fulgoran-rock',position={{x,y}}}} end end s.set_tiles(t,true,false)
 for x={X-3},{X+20} do for y={Y-3},{Y+13} do s.create_entity{{name='scrap',position={{x+0.5,y+0.5}},amount=100000}} end end
 s.create_entity{{name='electric-energy-interface',position={{{X-9},{Y+4}}},force=F}} s.create_entity{{name='substation',position={{{X-6},{Y+4}}},force=F}}
 s.create_entity{{name='lightning-rod',position={{{X-9}+0.5,{Y+9}+0.5}},force=F}} s.create_entity{{name='medium-electric-pole',position={{{X}-0.5,{Y}+4.5}},force=F}} rcon.print('field laid')"""))
paste(1); print(lua("wire", f"{X-1},{Y+4}", f"{X+6},{Y+4}")); lua("feed", f"out:-@{X},{Y+5}")
run(60); window("1 segment", 3)
before = set(lua("mode", "stamp", f"{X-2},{Y},{X+6},{Y+11}").split("\n"))
paste(3)
now = set(lua("mode", "stamp", f"{X-2},{Y},{X+6},{Y+11}").split("\n"))
print(f"grown to 3: standing {len(before)}, gone or changed {len(before - now)}")
run(30); window("3 segments", 1); window("3 segments again", 1)
lua("mode", "shut", f"{X},{Y+5}"); run(90); window("output full", 1); lua("mode", "open", f"{X},{Y+5}"); run(10); window("drained (chest emptied)", 0.2); window("drained", 1)
