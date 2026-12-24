-- the mall's belts by lane, one row each
local s=game.surfaces[1]
local A={left_top={-6,28},right_bottom={48,50}}
local g={} for _,b in pairs(s.find_entities_filtered{type={'transport-belt','underground-belt','splitter'},area=A}) do local p=b.position local function c(i) local l=b.get_transport_line(i) local q=l.get_contents() local n,k=0,'' for _,v in pairs(q) do n=n+v.count k=v.name:sub(1,1)..(v.name:find('gear') and 'G' or v.name:find('circuit') and 'C' or v.name:find('ore') and 'O' or v.name:find('steel') and 'S' or v.name:find('stone') and 'T' or '') end return n==0 and '.' or k..n end
 local d=({[0]='^',[4]='>',[8]='v',[12]='<'})[b.direction] g[math.floor(p.y)]=g[math.floor(p.y)] or {} table.insert(g[math.floor(p.y)],{math.floor(p.x),d..c(1)..'/'..c(2)}) end
local ys={} for y in pairs(g) do ys[#ys+1]=y end table.sort(ys) for _,y in ipairs(ys) do table.sort(g[y],function(a,b) return a[1]<b[1] end) local t={} for _,v in ipairs(g[y]) do t[#t+1]=v[1]..v[2] end rcon.print(y..': '..table.concat(t,' ')) end
