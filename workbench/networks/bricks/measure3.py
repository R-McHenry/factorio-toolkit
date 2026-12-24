"""The same facts as measure.py for raised rails, ramps and supports -> clash3.txt
  O nameA dA nameB dB dx,dy ...   the two, not joined, are put in one block
  C nameA dA nameB dB dx,dy ...   B cannot be placed by hand where A stands (only for pairs with a ramp or a support in them)
  B layer name d dx,dy ...        a signal of that layer (ground, elevated) centred there is in the way of the rail, ramp or support
`python3.12 measure3.py` needs about two minutes, in parts."""
import sys, time
import game
from kit import SYMMETRIC, STEP
from measure import kinds
UP = lambda n: 'elevated-' + n if n != 'straight-rail' else 'elevated-straight-rail'
def go(A, B, far, hand):
    """Lines O (and C if `hand`) for every A turned to its first quarter against every B."""
    L = lambda K: ','.join('{"%s",%d,%g,%g}' % (*k, *v) for k, v in K)
    return game.lua(f'''local s=game.surfaces["measure#"]; local out={{}}; local n,odd=0,0; local M=defines.build_check_type.manual
for _,a in ipairs{{{L(A)}}} do
  local A=s.create_entity{{name=a[1],position={{a[3],a[4]}},direction=a[2],force="player"}}
  if A.position.x~=a[3] or A.position.y~=a[4] then odd=odd+1 end
  for _,b in ipairs{{{L(B)}}} do local l,c={{}},{{}}
    for x=-{far},{far} do for y=-{far},{far} do local bx,by=a[3]+x,a[4]+y
      if (bx-b[3])%2==0 and (by-b[4])%2==0 and not (x==0 and y==0 and a[1]==b[1] and a[2]==b[2]) then n=n+1
        if {'true' if hand else 'false'} and not s.can_place_entity{{name=b[1],position={{bx,by}},direction=b[2],force="player",build_check_type=M}} then c[#c+1]=x..","..y end
        if b[1]~="rail-support" and a[1]~="rail-support" then local B=s.create_entity{{name=b[1],position={{bx,by}},direction=b[2],force="player"}}
         if not B or B.position.x~=bx or B.position.y~=by then odd=odd+1 else
          if A.is_rail_in_same_rail_block_as(B) then l[#l+1]=x..","..y end B.destroy() end end end end end
    if #l>0 then out[#out+1]="O "..a[1].." "..a[2].." "..b[1].." "..b[2].." "..table.concat(l," ") end
    if #c>0 then out[#out+1]="C "..a[1].." "..a[2].." "..b[1].." "..b[2].." "..table.concat(c," ") end end
  A.destroy() end
out[#out+1]="N "..n.." odd "..odd; rcon.print(table.concat(out,"\\n"))''').split('\n')
def lights(A, layer, far=20):
    """Signals of a layer, tried one by one: as the ghost of a blueprint that is then revived."""
    L = ','.join('{"%s",%d,%g,%g}' % (*k, *v) for k, v in A)
    return game.lua(f'''local s=game.surfaces["measure#"]; local out={{}}; local n,odd=0,0; local I=game.create_inventory(1); I[1].set_stack("blueprint"); local bp=I[1]
bp.set_blueprint_entities{{{{entity_number=1,name="rail-signal",position={{0.5,0.5}},direction=0,rail_layer="{layer}"}}}}
for _,a in ipairs{{{L}}} do local l={{}}
  local e=s.create_entity{{name=a[1],position={{a[3]+20,a[4]+20}},direction=a[2],force="player"}}
  for x=-{far}+0.5,{far} do for y=-{far}+0.5,{far} do if math.abs(x)<4 and math.abs(y)<11 then local p={{e.position.x+x,e.position.y+y}}; n=n+1
    local g=bp.build_blueprint{{surface=s,force="player",position=p,build_mode=defines.build_mode.normal}}; local ok=false
    if g[1] then if g[1].position.x~=p[1] or g[1].position.y~=p[2] then odd=odd+1 end
      local _,r=g[1].revive(); if r then ok=true; if r.rail_layer~=defines.rail_layer.{layer} then odd=odd+1 end r.destroy() elseif g[1] and g[1].valid then g[1].destroy() end end
    if not ok then l[#l+1]=x..","..y end end end end
  e.destroy(); out[#out+1]="B {layer} "..a[1].." "..a[2].." "..table.concat(l," ") end
I.destroy(); out[#out+1]="N "..n.." odd "..odd; rcon.print(table.concat(out,"\\n"))''').split('\n')
def pillars(low, ramp):
    """What cannot be placed by hand where a support stands on a joint of heading d (0-3), and the support after the other."""
    import random; r = random.Random(2); at = {}; x, y, h = 1, 0, 0
    for _ in range(9000):
        x, y, h = (lambda g: (x + g[4], y + g[5], g[6]))(STEP[h, r.choice([s for s in 'SLR' if (h, s) in STEP])]); at.setdefault(h % 8, set()).add((x % 2, y % 2))
    assert all(len(v) == 1 for v in at.values()), at
    A = [(d, *next(iter(at[d]))) for d in range(4)]; L = lambda K: ','.join('{"%s",%d,%g,%g}' % (*k, *v) for k, v in K); B = low + ramp + [(('rail-support', d), next(iter(at[d]))) for d in range(8)]
    return game.lua(f'''local s=game.surfaces["measure#"]; local out={{}}; local n,odd=0,0; local M=defines.build_check_type.manual
for _,a in ipairs{{{','.join('{%d,%g,%g}' % a for a in A)}}} do
  for _,b in ipairs{{{L(B)}}} do local c={{}}
    for x=-13,13 do for y=-13,13 do local bx,by=a[2]+x,a[3]+y
      if (bx-b[3])%2==0 and (by-b[4])%2==0 then n=n+1
        local A=s.create_entity{{name="rail-support",position={{a[2],a[3]}},direction=a[1],force="player"}}; local one=s.can_place_entity{{name=b[1],position={{bx,by}},direction=b[2],force="player",build_check_type=M}}; A.destroy()
        local B=s.create_entity{{name=b[1],position={{bx,by}},direction=b[2],force="player"}}; local two=s.can_place_entity{{name="rail-support",position={{a[2],a[3]}},direction=a[1],force="player",build_check_type=M}}; B.destroy()
        if one~=two then odd=odd+1 end; if not (one and two) then c[#c+1]=x..","..y end end end end
    if #c>0 then out[#out+1]="C rail-support "..a[1].." "..b[1].." "..b[2].." "..table.concat(c," ") end end
  local l={{}}; local A=s.create_entity{{name="rail-support",position={{a[2],a[3]}},direction=a[1],force="player"}}
  for x=-4,3 do for y=-4,3 do if not s.can_place_entity{{name="rail-signal",position={{a[2]+x+0.5,a[3]+y+0.5}},direction=0,force="player",build_check_type=M}} then l[#l+1]=(x+0.5)..","..(y+0.5) end end end
  A.destroy(); out[#out+1]="B ground rail-support "..a[1].." "..table.concat(l," ") end
out[#out+1]="N "..n.." odd "..odd; rcon.print(table.concat(out,"\\n"))''').split('\n')
if __name__ == '__main__':
    K = {k: next(iter(v)) for k, v in kinds().items()}; low = sorted(K.items()); up = [((UP(n), d), v) for (n, d), v in low]; q1 = lambda L: [x for x in L if x[0][1] < 4]
    RAMP = [(('rail-ramp', d), (1, 0) if d % 8 == 0 else (0, 1)) for d in (0, 4, 8, 12)]
    game.clear(); game.lua('''local s=game.create_surface("measure#",{width=200,height=200}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({0,0},3); s.force_generate_chunk_requests(); game.forces.player.research_all_technologies(); rcon.print("ok")''')
    parts = [('raised over ground', q1(low), up, 10, False), ('raised over raised', q1(up), up, 10, False), ('ramp and ground', RAMP[:1], low, 13, True), ('ramp and raised', RAMP[:1], up, 13, False), ('ramp and ramp', RAMP[:1], RAMP, 18, True)]
    out = []
    for nm, *a in parts: t = time.time(); r = go(*a); print(nm, len(r) - 1, 'lines', r[-1], f'{time.time()-t:.0f} s', flush=True); out += r[:-1]
    for layer, A in (('elevated', q1(up)), ('elevated', RAMP[:1]), ('ground', RAMP[:1]), ('ground', q1(low))):
        t = time.time(); r = lights(A, layer); print('signals', layer, r[-1], f'{time.time()-t:.0f} s', flush=True); out += r[:-1]
    t = time.time(); r = pillars(low, RAMP); print('supports', r[-1], f'{time.time()-t:.0f} s', flush=True); out += r[:-1]
    open('clash3.txt', 'w').write('\n'.join(out) + '\n')
