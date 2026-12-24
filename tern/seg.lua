-- fluid segments: who hangs on which net, with how much of what it could hold
local s=game.surfaces[1] local S={}
for _,n in ipairs{"oil-refinery","chemical-plant","storage-tank","assembling-machine-2"} do for _,e in pairs(s.find_entities_filtered{name=n,force="player"}) do
  local fb=e.fluidbox for i=1,#fb do local ok,id=pcall(function() return fb.get_fluid_segment_id(i) end)
    if ok and id then local c=fb.get_fluid_segment_contents(i) or {} local nm='' local am=0 for k,v in pairs(c) do nm=k am=v end
      S[id]=S[id] or {f=nm,a=math.floor(am),cap=math.floor(fb.get_capacity(i)),w={}} local q=S[id].w q[#q+1]=n:sub(1,4)..'@'..e.position.x..','..e.position.y end end end end
for id,q in pairs(S) do rcon.print(id..' '..q.f..' '..q.a..'/'..q.cap..' '..table.concat(q.w,' ')) end
