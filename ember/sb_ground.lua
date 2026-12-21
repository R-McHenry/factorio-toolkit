local s=game.surfaces.nauvis
local r={}
for y=-56,220,4 do
 local a=''
 for x=196,440,4 do
  local b={{x,y},{x+4,y+4}}
  a=a..(not s.is_chunk_generated({math.floor(x/32),math.floor(y/32)}) and '?' or s.count_tiles_filtered{area=b,collision_mask='water_tile'}>0 and '~' or s.count_entities_filtered{area=b,type='cliff'}>0 and '#' or s.count_entities_filtered{area=b,force='enemy'}>0 and '!' or '.')
 end
 r[#r+1]=a
end
rcon.print(helpers.table_to_json({ground=r}))
