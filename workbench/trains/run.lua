local function tree() local c={} for i=0,5 do c[#c+1]={x=1+48*i,side=i%2==0 and "N" or "S",name=i%2==0 and "A" or "B"} end return c end
local function two() local c={} for i=0,2 do c[#c+1]={x=1+48*i,side=i%2==0 and "N" or "S",name="A"} end for i=0,2 do c[#c+1]={x=223+48*i,side=i%2==0 and "N" or "S",name="B"} end return c end
local C,R="rail-chain-signal","rail-signal"
local five,six={1,2,3,4,5},{1,2,3,4,5,6}
local V={{"tree-regular",function() return {cols=tree(),inner=R,exit=R,limit=1,trains=five} end},
 {"tree-chain",function() return {cols=tree(),inner=C,exit=C,limit=1,trains=five} end},
 {"tree-chain-full",function() return {cols=tree(),inner=C,exit=C,limit=1,trains=six} end},
 {"tree-chain-nolimit",function() return {cols=tree(),inner=C,exit=C,trains=five} end},
 {"hybrid-hold",function() return {cols=two(),inner=C,exit=C,limit=1,trains=five,link=R} end},
 {"hybrid-hold-3trains",function() return {cols=two(),inner=C,exit=C,limit=1,trains={1,2,4},link=R} end},
 {"hybrid-through",function() return {cols=two(),inner=C,exit=C,limit=1,trains=five,link=C} end}}
for _,v in ipairs(V) do for seed=1,4 do BUILD(v[1].."#"..seed,v[2](),seed) end end
script.on_nth_tick(31,function(ev) for _,q in pairs(TT.trains) do if q.t.valid then
  if q.t.speed~=0 then q.last=ev.tick end
  local st=q.t.state; if st==defines.train_state.wait_station and q.state~=st then q.n=q.n+1 end; q.state=st end end end)
rcon.print("built "..#TT.trains.." trains")
