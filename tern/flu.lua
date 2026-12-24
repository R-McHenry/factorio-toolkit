-- flu.lua FLUID...: where a fluid stands: each fluid segment with its contents, box and machines
local w=ARGS.words; local s=game.surfaces[1]; local want={} for _,x in pairs(w) do want[x]=true end
local seg={}
for _,e in pairs(s.find_entities_filtered{force='player'}) do local fb=e.fluidbox if fb and #fb>0 then for i=1,#fb do
 local id=fb.get_fluid_segment_id(i); local f=fb[i]; local flt=fb.get_filter(i); local n=f and f.name or (flt and flt.name) or '-'
 if id and (want[n]) then local q=seg[id] or {n=n,a=0,x0=1e9,y0=1e9,x1=-1e9,y1=-1e9,c=0,m={}} seg[id]=q; q.c=q.c+1
  local t=fb.get_fluid_segment_contents(i); q.a=0 for _,v in pairs(t or {}) do q.a=q.a+v end
  local p=e.position q.x0=math.min(q.x0,p.x) q.x1=math.max(q.x1,p.x) q.y0=math.min(q.y0,p.y) q.y1=math.max(q.y1,p.y)
  if e.name~='pipe' and e.name~='pipe-to-ground' then local k=e.name q.m[k]=(q.m[k] or 0)+1 end end end end end
for id,q in pairs(seg) do local m={} for k,v in pairs(q.m) do m[#m+1]=k..'x'..v end rcon.print(string.format('%s seg %d amount %.0f parts %d box %d,%d..%d,%d %s',q.n,id,q.a,q.c,q.x0,q.y0,q.x1,q.y1,table.concat(m,' '))) end
