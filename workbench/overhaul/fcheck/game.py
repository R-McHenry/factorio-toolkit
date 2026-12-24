import subprocess, sys
from fk.facts.catalog import Catalog
from fk.layout import blueprint as B, loads
s = B.encode(B.to_blueprint(loads(open('one.fkp').read()), Catalog.load())); x = sys.argv[1]
lua = f'''local s=game.surfaces[1]; s.request_to_generate_chunks({{0,0}},3); s.force_generate_chunk_requests() local inv=game.create_inventory(1) local r=inv[1].import_stack("{s}") local g=inv[1].build_blueprint{{surface=s,force="player",position={{{x},0}},build_mode=defines.build_mode.superforced}} local o={{}}
for _,e in pairs(g) do local ok,ent=e.revive() if ent then local f={{}} for i=1,ent.filter_slot_count do local q=ent.get_filter(i) if q then f[#f+1]=type(q.name)=="string" and q.name or q.name.name end end o[#o+1]=ent.name.." use_filters="..tostring(ent.use_filters).." ["..table.concat(f,",").."]" else o[#o+1]="not built" end end rcon.print(#g.." ghosts; "..table.concat(o,"; "))'''
open(f'b{x}.lua', 'w').write(lua)
