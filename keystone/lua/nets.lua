-- reading: the roboport networks of nauvis: each one's ports, robots, and which ports are its nearest strangers
local o,all={},{}
for i,n in pairs(game.forces.player.logistic_networks.nauvis or {}) do local t={} for _,c in pairs(n.cells) do local p=c.owner.position t[#t+1]=p.x..","..p.y all[#all+1]={i,p,c} end
  o[#o+1]="net "..i..": "..n.all_construction_robots.." robots ("..n.available_construction_robots.." free) at "..table.concat(t,"  ") end
for a=1,#all do for b=a+1,#all do local A,B=all[a],all[b] if A[1]~=B[1] then local dx,dy=math.abs(A[2].x-B[2].x),math.abs(A[2].y-B[2].y)
  if math.max(dx,dy)<70 then o[#o+1]=A[2].x..","..A[2].y.." and "..B[2].x..","..B[2].y.." lie "..dx..","..dy.." apart, radius "..A[3].logistic_radius.."/"..A[3].logistics_connection_distance end end end end
rcon.print(table.concat(o,"\n"))
