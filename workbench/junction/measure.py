"""Measure two facts of rail pieces in the game, for every pair of pieces near each other -> clash.txt
  O nameA dA nameB dB dx,dy ...   the two rails, not joined, are put in one block (they overlap)
  B name d dx,dy ...              a signal centred at that offset from the rail collides with it
Only the pairs that do are listed. Directions of B are given for A turned to its first quarter (dA < 4)."""
import random, collections, sys
import game
from kit import STEP, SYMMETRIC, turn
def kinds():
    """Each (name, direction) with the parity of the places it can take: found by walking the joints."""
    r = random.Random(1); at = collections.defaultdict(set); x, y, h = 1, 0, 0
    for _ in range(20000):
        n, px, py, d, gx, gy, gh = STEP[h, r.choice([s for s in 'SLR' if (h, s) in STEP])]
        d = d % 8 if n in SYMMETRIC else d
        at[n, d].add(((x + px) % 2, (y + py) % 2)); x, y, h = x + gx, y + gy, gh
    return {k: v for k, v in at.items()}
if __name__ == '__main__':
    K = kinds(); assert all(len(v) == 1 for v in K.values()), K
    K = {k: next(iter(v)) for k, v in K.items()}
    game.clear()
    L = ','.join('{"%s",%d,%g,%g}' % (*k, *v) for k, v in sorted(K.items()))
    o = game.lua(f'''local s=game.create_surface("measure#",{{width=200,height=200}}); s.generate_with_lab_tiles=true
s.request_to_generate_chunks({{0,0}},3); s.force_generate_chunk_requests()
local K={{{L}}}; local out={{}}; local n,bad=0,0
for _,a in ipairs(K) do if a[2]<4 then
  local A=s.create_entity{{name=a[1],position={{a[3],a[4]}},direction=a[2],force="player"}}
  for _,b in ipairs(K) do local l={{}}
    for x=-10,10 do for y=-10,10 do local bx,by=a[3]+x,a[4]+y
      if (bx-b[3])%2==0 and (by-b[4])%2==0 and not (x==0 and y==0 and a[1]==b[1] and a[2]==b[2]) then n=n+1
        local B=s.create_entity{{name=b[1],position={{bx,by}},direction=b[2],force="player"}}
        if not B or B.position.x~=bx or B.position.y~=by then bad=bad+1 else
          if A.is_rail_in_same_rail_block_as(B) then l[#l+1]=x..","..y end B.destroy() end end end end
    if #l>0 then out[#out+1]="O "..a[1].." "..a[2].." "..b[1].." "..b[2].." "..table.concat(l," ") end end
  A.destroy(); local l={{}}
  for x=-60,60 do for y=-60,60 do if x%2==1 and y%2==1 then local p={{a[3]+20+x/2-a[3]%1,a[4]+20+y/2}}
    local g=s.create_entity{{name="rail-signal",position=p,direction=0,force="player"}}; n=n+1
    if g and g.position.x==p[1] and g.position.y==p[2] then
      if not s.can_place_entity{{name=a[1],position={{a[3]+20,a[4]+20}},direction=a[2],force="player",build_check_type=defines.build_check_type.manual}} then l[#l+1]=(x/2)..","..(y/2) end else bad=bad+1 end
    if g then g.destroy() end end end end
  out[#out+1]="B "..a[1].." "..a[2].." "..table.concat(l," ") end end
out[#out+1]="N "..n.." bad "..bad; rcon.print(table.concat(out,"\\n"))''')
    lines = o.split('\n'); print(lines[-1], len(lines)); open('clash.txt', 'w').write('\n'.join(lines[:-1]) + '\n')
    for l in lines:
        if l[0] == 'B': print(l[:400])
