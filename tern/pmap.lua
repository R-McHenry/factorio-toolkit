-- pmap.lua X0 Y0 X1 Y1: pipes by what they hold (w water, c crude, h heavy, l light, g gas, a acid, b lube, 0 empty), machines as #
local w=ARGS.words; local s=game.surfaces[1]; local x0,y0,x1,y1=w[1]+0,w[2]+0,w[3]+0,w[4]+0
local N={water='w',['crude-oil']='c',['heavy-oil']='h',['light-oil']='l',['petroleum-gas']='g',['sulfuric-acid']='a',lubricant='b'}
for y=y0,y1 do local r={} for x=x0,x1 do local c='.' local e=s.find_entities_filtered{area={{x+.1,y+.1},{x+.9,y+.9}},force='player'}[1]
 if e then if e.type=='pipe' or e.type=='pipe-to-ground' then c='0' for n in pairs(e.get_fluid_contents()) do c=N[n] or '?' end if e.type=='pipe-to-ground' then c=c:upper() end elseif e.type=='transport-belt' or e.type=='underground-belt' then c='-' elseif e.type=='entity-ghost' then c='!' else c='#' end end r[#r+1]=c end rcon.print(string.format('%4d ',y)..table.concat(r)) end
for _,e in pairs(s.find_entities_filtered{area={{x0,y0},{x1,y1}},name='oil-refinery'}) do rcon.print(e.position.x..','..e.position.y..' '..serpent.line(e.get_fluid_contents())..' '..(e.get_recipe() and e.get_recipe().name or '-')) end
