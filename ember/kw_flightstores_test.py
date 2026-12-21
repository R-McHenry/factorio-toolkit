"""Feed only the three mall lanes to the tank and ammunition module."""
from fk.api import Oracle,read_layout
import json

def run():
    l=read_layout('kw_flightstores.fkp')
    parts=[]
    def put(item,x,y,d=None):
        parts.append(l.entity('supply/'+str(len(parts)),item,x,y,d))
    put('roboport',351,159)
    for y in (162,169):
        for x in range(329,336):put('transport-belt',x,y,4)
    for x in range(329,347):put('transport-belt',x,172,4)
    bins=[]
    for y,item in [(162,'iron-plate'),(169,'steel-plate'),(172,'copper-plate')]:
        d=-1 if y!=172 else 1
        for x in (329,331,333):
            put('steel-chest',x,y+2*d)
            put('fast-inserter',x,y+d,0 if d<0 else 8)
            bins.append((x,y+2*d,item))
    with Oracle(name='kw-stores-test',research='none') as game:
        game.paste(l.with_entities(add=parts))
        def lua(s):
            return game._send("""local s=game.get_surface('oracle')
            local function bin(x,y) return s.find_entity('steel-chest',{x+.5,y+.5}) end
            """+s)
        lua(''.join(f"bin({x},{y}).insert{{name='{name}',count=2200}}\n" for x,y,name in bins))
        game.advance(4*3600)
        a=json.loads(lua("""rcon.print(helpers.table_to_json(bin(343,166).get_inventory(defines.inventory.chest).get_contents()))"""))
        print(a)
        qty={t['name']:t['count'] for t in a}
        assert qty['storage-tank']>=2 and qty['piercing-rounds-magazine']>=40,qty

if __name__=='__main__':run()
