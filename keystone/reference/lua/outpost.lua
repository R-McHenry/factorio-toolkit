-- Only looks: where a port one step further out can stand and how its power gets there. ARGS: PX,PY (a port that stands) TX,TY (about where the new one should). Prints pieces for a layout.
local s,F=game.surfaces.nauvis,game.forces.player local function xy(w) local a,b=w:match("(-?%d+),(-?%d+)") return tonumber(a),tonumber(b) end
for i=1,#ARGS.words,2 do local px,py=xy(ARGS.words[i]) local tx,ty=xy(ARGS.words[i+1])
  local function spot(name,x,y,r,ok) local b,bd for a=-r,r do for c=-r,r do local X,Y=x+a,y+c local d=a*a+c*c if (not bd or d<bd) and s.can_place_entity{name=name,position={X,Y},force=F,build_check_type=defines.build_check_type.manual_ghost,forced=true} and (not ok or ok(X,Y)) then local clear=s.count_entities_filtered{force="player",area={{X-2.5,Y-2.5},{X+2.5,Y+2.5}},type={"electric-turret","transport-belt","ammo-turret","roboport","electric-pole","inserter","pipe"}}==0 if clear then b,bd={X,Y},d end end end end return b end
  local port=spot("roboport",tx,ty,10,function(X,Y) return math.abs(X-px)<=49 and math.abs(Y-py)<=49 end)
  local src,sd for _,e in pairs(s.find_entities_filtered{type="electric-pole",position={px,py},radius=20,force=F}) do if e.name~="small-electric-pole" then local d=(e.position.x-port[1])^2+(e.position.y-port[2])^2 if not sd or d<sd then src,sd=e,d end end end
  local o,last,reach={}, {src.position.x,src.position.y}, src.name=="big-electric-pole" and 28 or 7.5 o[1]="s "..src.name.." "..math.floor(src.position.x-(src.name=="big-electric-pole" and 0 or .5)+.001)..","..math.floor(src.position.y-(src.name=="big-electric-pole" and 0 or .5)+.001)
  local ex,ey=port[1]+(port[1]>last[1] and -3 or 3),port[2]
  for n=1,6 do local dx,dy=ex-last[1],ey-last[2] local d=(dx*dx+dy*dy)^.5 local f=math.min(1,(reach-1)/d) local lx,ly=last[1],last[2]
    local q=spot("big-electric-pole",math.floor(lx+dx*f+.5),math.floor(ly+dy*f+.5),f==1 and 1 or 6,function(X,Y) return (X-lx)^2+(Y-ly)^2<=reach*reach and not (math.abs(X-port[1])<3 and math.abs(Y-port[2])<3) and (f<1 or (math.abs(X-port[1])<=4 and math.abs(Y-port[2])<=3)) end)
    if not q then o[#o+1]="NO SPOT" break end o[#o+1]="b"..n.." big-electric-pole "..q[1]..","..q[2] last=q reach=29 if f==1 then break end end
  o[#o+1]="p roboport "..port[1]..","..port[2] rcon.print(ARGS.words[i].." -> "..table.concat(o," | ")) end
