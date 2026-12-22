"""Supply the starter circuit workshops from the first plastic belt.
Check the planned area in both plans and run an isolated belt to chest test.
"""
from pathlib import Path
import json, re, sys
from fk.api import Catalog, Oracle, asks, elaborate, force, judge, read_layout, standing_layout
from fk.layout.text import dumps

STEM='kw_resin_stock'


def stock(build=False):
    cat=Catalog.load()
    design=elaborate(STEM+'.fk')
    site=standing_layout(design)
    table=asks(design)
    checked=judge(design,site,table)
    bad=[x for x in (*design.findings,*table.findings,*checked.findings) if not x.warning]
    assert not bad and checked.verdict.complete,bad
    path=Path(STEM+'.fkp')
    content=dumps(site,cat)
    if build:path.write_text(content,encoding='utf8')
    assert content==path.read_text()
    return site


def clearance(site):
    from kw_districts import layout
    from kw_rim import terrain
    cat=Catalog.load()
    cells={p for e in site.entities.values() for p in site.cells(cat,e)}
    chunks,blocked,_=terrain()
    assert len(cells)==5 and not cells & blocked
    assert {(x//32,y//32)for x,y in cells}<=chunks
    for fn in ['kilnway.plan','kilnway-open.plan']:
        draft=Path(fn).read_text()
        found={}
        for stem,x,y in re.findall(r'^  \w+: paste ([\w-]+)\.fkp @(-?\d+),(-?\d+) ghosts',draft,re.M):
            if stem==STEM:continue
            l=layout(stem)
            for e in l.entities.values():
                u,v=l.xy(e);i,j=int(x)+u,int(y)+v
                if not (80<i<112 and 90<j<112):continue
                for a,b in l.cells(cat,e):
                    assert (a+int(x),b+int(y)) not in cells,(fn,stem,a,b)
                found[i,j]=(e.name,l.dir(e) or 0)
        assert found[96,97][0]=='small-electric-pole'
        for x in (95,97):
            assert found[x,100]==('transport-belt',12)
        assert found[88,97][0]=='roboport'
        assert draft.count('resinStock: paste '+STEM+'.fkp @0,0 ghosts strict')==1
        assert draft.count('wire @96,97 small-electric-pole @96,101 small-electric-pole copper')==1
        loads=re.findall(r'carry plastic-bar (\d+) in @(\d+),-23 --slot (\d+)',draft)
        assert sorted(int(x) for _,x,_ in loads)==[16,24,28,36,39,47,50,58]
        assert all(n=='18' and index=='0' for n,_,index in loads)
        assert cat.recipe('advanced-circuit')['ingredients'][0]['name']=='plastic-bar'
        print(fn,'two belt pickups, grid, logistic coverage and eight press deliveries checked')


def lab(site):
    with Oracle(name='kw-resin-stock',research='none') as game:
        # Place the same port, local power pole and westbound belt as the main factory.
        add=[site.entity('supply','roboport',88,97),site.entity('relay','small-electric-pole',96,97)]
        add+=[site.entity('feed'+str(x),'transport-belt',x,100,12)for x in range(95,106)]
        add.extend([site.entity('extra','small-electric-pole',101,101),
                    site.entity('feedPole','small-electric-pole',106,101),
                    site.entity('input','steel-chest',105,102),
                    site.entity('push','fast-inserter',105,101,8)])
        res=game.paste(site.with_entities(add=add))
        print('Field',res.revived,res.dark,flush=True)
        game.advance(180)
        # FK substitutes plain steel chests in the Oracle. This fixture has a
        # real port, so restore the two designed logistic chests for the test.
        game._send("""local s=game.get_surface('oracle')
for _,c in pairs(s.find_entities_filtered{name='steel-chest',area={{95,102},{98,103}}}) do
 local p=c.position
 c.destroy()
 local b=s.create_entity{name='storage-chest',position=p,force='oracle'}
 b.get_inventory(defines.inventory.chest).set_bar(3)
end
rcon.print('loaded')""")
        setup=game._send("""local s=game.get_surface('oracle')
local boxes=s.find_entities_filtered{name='storage-chest',area={{95,102},{98,103}}}
local src=s.find_entity('steel-chest',{105.5,102.5})
rcon.print(helpers.table_to_json{count=#boxes,put=src and src.insert{name='plastic-bar',count=650}})""")
        print('Input',setup,flush=True)
        assert json.loads(setup)=={'count':2,'put':650}
        sample="""local s=game.get_surface('oracle')
local n=0
for _,c in pairs(s.find_entities_filtered{name='storage-chest',area={{95,102},{98,103}}}) do n=n+c.get_item_count('plastic-bar') end
rcon.print(n)"""
        game.advance(60*180)
        first=int(game._send(sample))
        game.advance(60*60)
        stop=int(game._send(sample))
        print('Network plastic at 180 and 240 seconds',first,stop,flush=True)
        assert 180<=first<=184 and first==stop
        game._send("""local s=game.get_surface('oracle')
local n=100
for _,c in pairs(s.find_entities_filtered{name='storage-chest',area={{95,102},{98,103}}}) do
 if n>0 then n=n-c.remove_item{name='plastic-bar',count=n} end
end
rcon.print(n)""")
        game.advance(60*120)
        after=int(game._send(sample))
        print('After withdrawing 100',after,flush=True)
        assert 180<=after<=184


if __name__=='__main__':
    force(research='none')
    module=stock('--build' in sys.argv)
    if '--only-lab' not in sys.argv:clearance(module)
    if '--lab' in sys.argv:lab(module)
