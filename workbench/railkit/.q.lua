local s=game.surfaces["p5#"]; local E={}; for _,p in ipairs{{-27,-1,"A"},{101,-87,"B"}} do local e=s.find_entities_filtered{type="train-stop",position={p[1],p[2]},radius=1}[1]; e.backer_name=p[3]; E[p[3]]=e end
local o={}; for _,p in ipairs{{-28,1,1,0,12,"A"},{99,-88,0,1,0,"B"}} do local l={}
 for k,n in ipairs{"locomotive","cargo-wagon","locomotive"} do local q=4+7*(k-1); l[k]=s.create_entity{name=n,position={p[1]+q*p[3],p[2]+q*p[4]},direction=k==3 and (p[5]+8)%16 or p[5],force="player"} end
 local t=l[1].train; for n,e in pairs(E) do if n~=p[6] then local R=game.train_manager.request_train_path{train=t,goals={{train_stop=e}}}; if R.found_path then o[#o+1]=p[6]..">"..n end end end
 for k=1,3 do l[k].destroy() end end rcon.print("P "..table.concat(o," "))