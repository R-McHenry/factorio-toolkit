-- coarse map of ground: S tiles a letter. ~ water, ^ cliff, T many trees, c copper, i iron, k coal, s stone, o oil, B nest, ? unseen
local x0,y0,x1,y1,S=table.unpack((function() local t={} for _,w in ipairs(ARGS.words) do t[#t+1]=tonumber(w) end return t end)())
local s=game.surfaces.nauvis local f=game.forces.player local R={['copper-ore']='c',['iron-ore']='i',coal='k',stone='s',['crude-oil']='o',['uranium-ore']='u'}
rcon.print('x '..x0..' step '..S)
for y=y0,y1,S do local r='' for x=x0,x1,S do local a={{x,y},{x+S,y+S}} local c='.'
 if not f.is_chunk_charted(s,{math.floor(x/32),math.floor(y/32)}) then c='?' else
 local res=s.find_entities_filtered{area=a,type='resource',limit=1}[1]
 if s.count_entities_filtered{area=a,type='unit-spawner'}>0 then c='B' elseif res then c=R[res.name] or 'r' elseif s.count_tiles_filtered{area=a,name={'water','deepwater','water-green','deepwater-green','water-shallow'}}>0 then c='~' elseif s.count_entities_filtered{area=a,type='cliff'}>0 then c='^' elseif s.count_entities_filtered{area=a,type='tree'}>S*S/6 then c='T' end end r=r..c end rcon.print(string.format('%5d ',y)..r) end
