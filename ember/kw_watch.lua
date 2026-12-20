local s=game.surfaces.nauvis
local r={}
for _,p in ipairs({{30,-160},{30,-70},{50,-42},{105,-20},{105,29},{100,36},{105,56},{105,80},{88,82},{77,62},{91,70},{124,80},{124,81},{124,82},{124,83}}) do
 local e=s.find_entity('transport-belt',{p[1]+.5,p[2]+.5})
 if e then local a={};for i=1,2 do local t=e.get_transport_line(i);a[i]=#t>0 and t[1].name or '-' end;r[p[1]..','..p[2]]=a end
end
rcon.print(helpers.table_to_json(r))