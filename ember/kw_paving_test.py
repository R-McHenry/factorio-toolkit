"""Run the early concrete supply into the centrifuge shop on an isolated FK surface.

Supply ore, bricks, gears, steel, red circuits and water, with external power.
No concrete or centrifuge is supplied. Keep the actual inserters and belts.
"""
from pathlib import Path
from collections import Counter
import json
import re
import sys

from fk.api import Oracle,read_layout,Catalog
from fk.layout.record import Layout
from fk.geom.transform import Node

ROUTES='kw_flightpath_stock kw_flightpath_hoses kw_flightpath_paving kw_flightpath_ramp kw_aggregate kw_violet_finish'.split()


def verify(build=False):
    from kw_westbelts import compile_site
    cat=Catalog.load()
    # Original violet feed goes to two waves. Preserve all 223 positions.
    original=Path('kw_violet12_feed.ent').read_text()
    i=original.index('fast-inserter 235,112 W')
    for name,body in [('kw_aggregate',original[:i]),('kw_violet_finish',original[i:])]:
        p=Path(name+'.ent')
        if build:p.write_text(body,encoding='utf8')
        assert p.read_text()==body
    for f in ROUTES:compile_site(cat,build,f)
    def hardware(files):
        result=Counter()
        for f in files:
            p=read_layout(f+'.fkp')
            for e in p.entities.values():result[p.xy(e),e.name,p.dir(e) or 0,e.attrs]+=1
        return result
    assert hardware(ROUTES[-2:])==hardware(['kw_violet12_feed'])
    plan=Path('kilnway-open.plan').read_text(encoding='utf8')
    groups={tag:b for b in re.findall(r'^\[\n([\s\S]*?)^\]',plan,re.M)
            for tag in re.findall(r'^  (\w+): paste ',b,re.M)}
    assert groups['dockHoses']==groups['plantOil']
    assert groups['aggregate']==groups['plantBrick']
    assert groups['dockOre']==groups['dockRamp']==groups['dockPaving']
    assert 'research concrete' in groups['dockPaving']
    for key in ['dockHoses','aggregate','dockOre','plantMall','midUraniumProcessing']:
        assert all(phrase not in groups[key] for phrase in
                   ('research rocket-silo','done plantFlight','research productivity-module')),key
    print('Six FK layouts judged. Separate oil, masonry and paving orders precede launch.',flush=True)


def rig():
    site=Layout('paving',Node('paving'))
    kit=[]
    bins=[]
    def copy(stem,which=lambda x,y,n:True):
        part=read_layout(stem+'.fkp')
        for k,e in part.entities.items():
            x,y=part.xy(e)
            if which(x,y,e.name):
                kit.append(site.entity(stem+'/'+k,e.name,x,y,part.dir(e) or 0,e.attrs))
    for stem in ROUTES[:5]+['sb_mid_uranium_processing']:copy(stem)
    copy('kw_ore2',lambda x,y,n:y==-2 and 234<=x<=246)
    # Carry both inputs down the real ramp into F, including the sideload
    # at 298,182. Cut the other two trunks just before their production taps.
    copy('sb_finish',lambda x,y,n:297<=x<=303 and y in (183,184))
    def hall(x,y,n):
        return ((x,y)==(351,159) or (x==278 and 165<=y<=171) or (x==282 and 160<=y<=171)
                or (x==298 and 165<=y<=182) or (x in (297,299) and y in (182,183))
                or (x,y) in ((279,170),(283,163),(299,171))
                or (y in (162,169,170) and x>={162:283,169:279,170:299}[y]))
    copy('sb_midhall',hall)
    def feed(x,y,dx,dy,item):
        def add(kind,c,d=0):
            kit.append(site.entity('supply/'+str(len(kit)),kind,*c,d))
        add('steel-chest',(x,y))
        add('fast-inserter',(x+dx,y+dy),{(1,0):12,(-1,0):4,(0,-1):8,(0,1):0}[dx,dy])
        bins.append((x,y,item))
    feed(248,-2,-1,0,'iron-ore')
    feed(179,107,1,0,'stone-brick')
    feed(276,171,1,0,'steel-plate')
    feed(280,171,-1,0,'advanced-circuit')
    feed(282,173,0,-1,'iron-gear-wheel')
    return site.with_entities(add=kit),bins


def lab():
    site,bins=rig()
    with Oracle(name='kw-paving',research='none') as o:
        o.paste(site)
        def lua(s):
            return o._send("""local s=game.get_surface('oracle')
            local function bin(x,y) return s.find_entity('steel-chest',{x+.5,y+.5}) end
            """+s)
        # Restore the network chest that the oracle substitutes on paste.
        lua("""local old=bin(337,166)
            local chest={name='storage-chest',position=old.position,force=old.force}
            old.destroy()
            s.create_entity(chest)
            local src=s.create_entity{name='infinity-pipe',position={212.5,37.5},force='player'}
            src.set_infinity_pipe_filter{name='water',percentage=1,mode='at-least'}
            """+''.join(f"bin({x},{y}).insert{{name='{item}',count=2400}}\n" for x,y,item in bins))
        print('Installed',len(site.entities),'positions. Supplied raw inputs at the district edges.',flush=True)
        for _ in range(5):
            o.advance(60*300)
            result=json.loads(lua("""
            local result={count=s.find_entity('storage-chest',{337.5,166.5}).get_item_count('centrifuge'),concrete=0,feed={}}
            for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
              local r=e.get_recipe().name
              local input={}
              for _,k in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do input[k.name]=k.count end
              result.feed[tostring(e.position.x)]={e.products_finished,input}
              if r=='centrifuge' then
                for k,v in pairs(defines.entity_status) do if v==e.status then result.reason=k end end
                result.sources={}
                for _,pt in pairs({{333.5,162.5},{334.5,169.5},{333.5,170.5}}) do
                  local b=s.find_entity('transport-belt',pt)
                  result.sources[tostring(pt[2])]={b.get_transport_line(1).get_contents(),b.get_transport_line(2).get_contents()}
                end
              end
              if r=='concrete' then result.concrete=result.concrete+10*e.products_finished end
            end
            rcon.print(helpers.table_to_json(result))
            """))
            print('After',5*(_+1),'min',result,flush=True)
            if result['count']>=6:break
            assert result['concrete']>0
            if _>=1:assert result['count'] or result['feed']['334.5'][1],result
        assert result['count']>=6 and result['concrete']>=600,result


if __name__=='__main__':
    verify('--build' in sys.argv)
    if '--lab' in sys.argv:lab()
