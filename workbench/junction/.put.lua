do local s=game.surfaces["pair27#0"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{56,-1,1,0,12,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#1"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{56,-1,1,0,12,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#2"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{-1,-26,0,-1,8,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#3"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{-1,-26,0,-1,8,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#4"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{-1,-26,0,-1,8,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#5"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{3,28,0,1,0,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#6"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{3,28,0,1,0,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#7"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{3,28,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#8"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#9"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#10"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"N"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#11"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{56,-1,1,0,12,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#12"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{-1,-26,0,-1,8,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#13"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{-1,-26,0,-1,8,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#14"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{-1,-26,0,-1,8,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#15"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{3,28,0,1,0,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#16"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{3,28,0,1,0,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#17"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{3,28,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#18"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#19"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#20"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"S"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#21"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{-1,-26,0,-1,8,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#22"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{-1,-26,0,-1,8,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#23"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{-1,-26,0,-1,8,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#24"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{3,28,0,1,0,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#25"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{3,28,0,1,0,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#26"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{3,28,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#27"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#28"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#29"]; local ts={}; for _,p in ipairs{{28,-1,1,0,12,"W"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#30"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{-1,-54,0,-1,8,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#31"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{-1,-54,0,-1,8,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#32"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{3,28,0,1,0,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#33"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{3,28,0,1,0,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#34"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{3,28,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#35"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#36"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#37"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"E"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#38"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"S"},{-1,-54,0,-1,8,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#39"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"S"},{3,28,0,1,0,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#40"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"S"},{3,28,0,1,0,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#41"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"S"},{3,28,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#42"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"S"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#43"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"S"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#44"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"S"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#45"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"W"},{3,28,0,1,0,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#46"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"W"},{3,28,0,1,0,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#47"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"W"},{3,28,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#48"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"W"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#49"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"W"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#50"]; local ts={}; for _,p in ipairs{{-1,-26,0,-1,8,"W"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#51"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"E"},{3,56,0,1,0,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#52"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"E"},{3,56,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#53"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"E"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#54"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"E"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#55"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"E"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#56"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"N"},{3,56,0,1,0,"W"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#57"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"N"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#58"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"N"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#59"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"N"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#60"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"W"},{-26,3,-1,0,4,"E"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#61"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"W"},{-26,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#62"]; local ts={}; for _,p in ipairs{{3,28,0,1,0,"W"},{-26,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#63"]; local ts={}; for _,p in ipairs{{-26,3,-1,0,4,"E"},{-54,3,-1,0,4,"N"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#64"]; local ts={}; for _,p in ipairs{{-26,3,-1,0,4,"E"},{-54,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end  do local s=game.surfaces["pair27#65"]; local ts={}; for _,p in ipairs{{-26,3,-1,0,4,"N"},{-54,3,-1,0,4,"S"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local o=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+o*p[3],p[2]+o*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 for _,k in pairs{1,3} do l[k].insert{name="nuclear-fuel",count=1} end
 l[1].train.schedule={current=1,records={{station=p[6],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end rcon.print("ok")