-- the hub's one wire, which the toolkit cannot draw: "read speed" (signal V) on the hub, a red wire to the fuel and
-- oxidizer plants, each enabled while V < N. What a player does in two windows. ARGS: surface N
local s=game.surfaces[ARGS.words[1]] local n=tonumber(ARGS.words[2])
local hub=s.platform.hub local cb=hub.get_or_create_control_behavior()
cb.read_speed=true cb.read_contents=false
local red=defines.wire_connector_id.circuit_red
local c,far=0,0
for _,e in pairs(s.find_entities_filtered{name="chemical-plant"}) do local r=e.get_recipe()
  if r and r.name:find("thruster") then
    local a,b=hub.get_wire_connector(red,true),e.get_wire_connector(red,true)
    if not a.is_connected_to(b) then if not a.connect_to(b,true) then far=far+1 end end
    local ecb=e.get_or_create_control_behavior()
    ecb.circuit_enable_disable=true
    ecb.circuit_condition={first_signal={type="virtual",name="signal-V"},comparator="<",constant=n}
    c=c+1 end end
rcon.print("speed "..n.." on "..c.." plants, out of wire reach "..far)
