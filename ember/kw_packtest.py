"""Joined Oracle run of the science lines. Supply the listed factory boundaries only."""
from pathlib import Path
import re,sys
from types import SimpleNamespace
from fk.api import Oracle, read_layout

def assembled():
    site=read_layout('kw_quarryfeed.fkp')
    more=[]
    def copy(name,include=lambda k,x,y: True):
        b=read_layout(name+'.fkp')
        for k,e in b.entities.items():
            if include(e.name,*b.xy(e)):
                more.append(site.entity(name+'/'+k,e.name,*b.xy(e),b.dir(e),e.attrs))
    for name in ('rangequarry','kw_packsteel','kw_violetfeed','kw_goldfeed',
                 'kw_purple','kw_yellow','kw_frames','kw_academy','sb_modules','sb_structures',
                 'kw_processors','kw_framefeed','kw_chipacid'):
        copy(name)
    copy('sb_launch',lambda k,x,y:y in (66,67) or k=='roboport')
    copy('sb_midhall',lambda k,x,y:k=='roboport' and x==276)
    copy('sb_finish',lambda k,x,y:x in (233,234) and 96<=y<=123)
    def add(k,x,y,d=None):
        more.append(site.entity('fixture/'+str((x,y)),k,x,y,d))
    fixtures=[]
    def supply(x,y,dx,dy,item):
        add('steel-chest',x,y)
        add('fast-inserter',x+dx,y+dy,{(0,1):0,(0,-1):8,(1,0):12,(-1,0):4}[dx,dy])
        fixtures.append((x,y,item))
    # Real launch and battery plants, empty bins, whole engine and plate connections.
    for x,y,item in [(204,60,'iron-plate'),(203,63,'copper-plate'),(211,57,'engine-unit'),(198,66,'steel-plate'),(214,71,'electronic-circuit')]:
        dx,dy=(0,1) if x==214 else (1,0)
        add('transport-belt',x,y,8 if dy else 4)
        supply(x-2*dx,y-2*dy,dx,dy,item)
    for x,y in [(-19,-15),(2,-22)]:add('pipe',x,y)
    for x,item in [(249,'electronic-circuit'),(250,'advanced-circuit')]:
        supply(x,64,0,1,item)
    for x in range(227,233):
        add('transport-belt',x,66,4)
        supply(x,64,0,1,'steel-plate')
    # Both high-volume input belts are supplied on both lanes.
    for x,end,item in [(236,65,'copper-plate'),(267,68,'electronic-circuit')]:
        for y in range(55,end+1):add('transport-belt',x,y,8)
        for y in (55,57,59,61):
            supply(x-2,y,1,0,item)
            supply(x+2,y,-1,0,item)
    supply(235,64,0,1,'plastic-bar')
    supply(266,67,0,1,'advanced-circuit')
    supply(234,94,0,1,'iron-plate')
    add('steel-chest',62,4)
    fixtures.append((62,4,'coal'))
    vein=next(l for l in Path('ember2survey.txt').read_text().splitlines() if l.startswith('resource stone '))
    ore={(int(x),int(y)):int(n) for x,y,n in re.findall(r'(-?\d+),(-?\d+)=(\d+)',vein)
         if 57<=int(x)<=75 and -24<=int(y)<0}
    return site.with_entities(add=more),fixtures,SimpleNamespace(resources={'stone':ore})

def run():
    site,fixtures,terrain=assembled()
    with Oracle(name='kw-packtest',research='none') as o:
        o.paste(site,terrain=terrain)
        def lua(s):
            return o._send("""local s=game.get_surface('oracle')
            local function at(n,x,y) return s.find_entity(n,{x+.5,y+.5}) end
            """+s)
        lua(''.join(f"at('steel-chest',{x},{y}).insert{{name='{item}',count=3200}}\n" for x,y,item in fixtures))
        # Oracle substitutes ordinary steel chests. Restore the two launch bins
        # to exercise the actual logistic conditions, with no logistic robots.
        lua("""for _,v in ipairs{{243,68},{274,95}} do
          local b=at('steel-chest',v[1],v[2])
          local spec={name='storage-chest',position=b.position,force=b.force}
          b.destroy()
          s.create_entity(spec)
        end""")
        def totals():
            return tuple(map(int,lua("""rcon.print(at('steel-chest',240,135).get_item_count('production-science-pack')..' '..at('steel-chest',229,135).get_item_count('utility-science-pack')..' '..at('storage-chest',243,68).get_item_count('low-density-structure')..' '..at('storage-chest',274,95).get_item_count('processing-unit'))""").split()))
        for i in range(20):
            lua("at('pipe',-19,-15).insert_fluid{name='lubricant',amount=800} at('pipe',2,-22).insert_fluid{name='sulfuric-acid',amount=1000}")
            o.advance(1800)
            if '--debug' in sys.argv and i%2:print(i//2+1,totals(),flush=True)
            if i==11:
                a=totals()
                print('Six minute warmup',a,flush=True)
        b=totals()
        rates=[(j-i)/4 for i,j in zip(a[:2],b[:2])]
        print('Final counts',b,'Purple and yellow per minute',rates,flush=True)
        if min(rates)<18:
            print(lua("""local t={}
            for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
              if e.position.x>180 then
                table.insert(t,{e.position.x,e.position.y,e.get_recipe().name,e.products_finished,e.get_inventory(defines.inventory.crafter_input).get_contents()})
              end
            end
            rcon.print(helpers.table_to_json(t))"""))
        assert min(rates)>=18,rates
        assert min(a[2:]+b[2:])>=50,(a,b)

if __name__=='__main__':run()
