SAMPLES=SAMPLES or {}; SAMPLES[#SAMPLES+1]=game.tick.."\t"..(function() local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do local h=tonumber(s.name:match("^run(%d+)#")); if h then
 local inn,stood,nop,hurt,moving,n=0,0,0,0,0,0; local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local cur={}
 for i,t in ipairs(ts) do n=n+1; local c=0; for _,w in ipairs(t.carriages) do local p=w.position; if math.abs(p.x-1)<h and math.abs(p.y-1)<h then c=c+1 end; if w.health<w.max_health then hurt=hurt+1 end end
  local z=N[t.state]; if #t.carriages~=3 then hurt=hurt+1 end; if c>0 then inn=inn+1; if z=="wait_signal" then stood=stood+1 end end; if z=="no_path" or z=="no_schedule" or z=="destination_full" then nop=nop+1 end
  if t.speed~=0 then moving=moving+1 end; cur[i]=t.schedule.current end
 o[#o+1]=s.name..";"..inn..";"..stood..";"..nop..";"..hurt..";"..moving..";"..n..";"..table.concat(cur,",") end end return table.concat(o,"|") end)()