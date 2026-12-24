-- coarse.lua X0 Y0 X1 Y1 STEP: resources and water, one letter a STEP square (i iron c copper k coal s stone u uranium o oil ~ water # cliff N nest)
local w=ARGS.words local x0,y0,x1,y1,q=tonumber(w[1]),tonumber(w[2]),tonumber(w[3]),tonumber(w[4]),tonumber(w[5] or 8) local s=game.surfaces[1]
for x=math.floor(x0/32),math.floor(x1/32) do for y=math.floor(y0/32),math.floor(y1/32) do if not s.is_chunk_generated({x,y}) then rcon.print('no chunk '..x..','..y) return end end end
local L={['iron-ore']='i',['copper-ore']='c',coal='k',stone='s',['uranium-ore']='u',['crude-oil']='o'}
local h='       ' for x=x0,x1-1,q do h=h..(((x-x0)/q)%5==0 and '|' or ' ') end rcon.print(h..'  | every '..(5*q)..' from '..x0)
for y=y0,y1-1,q do local l=string.format('%6d ',y) for x=x0,x1-1,q do local a={{x,y},{x+q,y+q}} local c='.'
 if s.count_tiles_filtered{area=a,collision_mask='water_tile'}>q*q/4 then c='~' end
 local b,n=nil,0 for k,v in pairs(L) do local m=s.count_entities_filtered{area=a,name=k} if m>n then b,n=v,m end end if n>=(b=='o' and 1 or q*q/3) then c=b end
 if s.count_entities_filtered{area=a,type='cliff'}>0 then c=(c=='.') and '#' or c:upper() end
 if s.count_entities_filtered{area=a,type='unit-spawner'}>0 then c='N' end l=l..c end rcon.print(l) end
