"""Isolated Factorio test of the installed acid route, mining, enrichment and fuel shop.

Only supply the starter acid tap, electricity, one stack of iron and research.
Use the early campaign stamps, the real ore patch and natural isotope rolls.
"""
import json
from pathlib import Path
import re
from types import SimpleNamespace

from fk.api import Oracle,read_layout
from fk.geom.transform import Node
from fk.layout.record import Layout


def fixture():
    plan=Path('kilnway-open.plan').read_text(encoding='utf8')
    tags={'plantWorks','plantCampus','chipAcid','oreService','plantNuclear',
          'oreBridge','uranium','isotopes','cellshop'}
    site=Layout('east',Node('east'))
    items=[]
    for tag,file in re.findall(r'^  (\w+): paste ([\w-]+\.fkp) @0,0 ',plan,re.M):
        if tag not in tags:continue
        tags.remove(tag)
        part=read_layout(file)
        for k,e in part.entities.items():
            if tag in ('plantWorks','plantCampus') and not k.startswith('batteryLine/'):continue
            items.append(site.entity(tag+'/'+k,e.name,*part.xy(e),part.dir(e) or 0,dict(e.attrs)))
    assert not tags
    site=site.with_entities(add=items)
    assert not any(dict(e.attrs).get('recipe')=='processing-unit' for e in items)
    with Path('../.game/ember/plays/kw_switch124.jsonl').open(encoding='utf8') as rows:
        survey=[json.loads(json.loads(l)['changed']['lines'][0]) for l in rows
                if 'kw_range.lua' in l and 'hostiles' in l][-1]
    return site,SimpleNamespace(resources={'uranium-ore':{(x,y):v for x,y,v in survey['ore']}})


SURFACE="local s=game.get_surface('oracle') "
READ="""
local r={ore=0,drills=0,spinning=0,processed=0,fuel=0,stored=0,overflow=0}
for _,e in pairs(s.find_entities_filtered{type={'resource','mining-drill','assembling-machine','container'}}) do
  if e.type=='resource' then r.ore=r.ore+e.amount end
  if e.type=='mining-drill' and e.mining_progress>0 then r.drills=r.drills+1 end
  if e.name=='centrifuge' then
    if e.products_finished>0 then r.spinning=r.spinning+1 end
    r.processed=r.processed+e.products_finished
  end
  if e.type=='assembling-machine' and e.get_recipe() and e.get_recipe().name=='uranium-fuel-cell' then
    r.fuel=10*e.products_finished
  end
  if e.type=='container' then
    r.stored=r.stored+e.get_item_count('uranium-fuel-cell')
    r.overflow=r.overflow+e.get_item_count('uranium-238')
  end
end
rcon.print(helpers.table_to_json(r))
"""


def lab():
    site,terrain=fixture()
    with Oracle(name='kw-ore-start',research='none') as o:
        o._send("for _,f in pairs(game.forces) do f.technologies['uranium-mining'].researched=true end")
        o.paste(site,terrain=terrain)
        print('Installed',len(site.entities),'entities from the early feed, mine and fuel shop',flush=True)
        def read():
            return json.loads(o._send(SURFACE+READ))
        stock=read()['ore']
        assert stock>0
        o._send(SURFACE+"""
        s.find_entity('pipe',{273.5,69.5}).destroy()
        local src=s.create_entity{name='infinity-pipe',position={2.5,-21.5},force='player'}
        src.set_infinity_pipe_filter{name='sulfuric-acid',percentage=1,mode='at-least'}
        s.find_entity('assembling-machine-2',{443.5,56.5}).insert{name='iron-plate',count=100}
        """)
        o.advance(60*90)
        dry=read()
        assert dry['ore']==stock and dry['processed']==0,dry
        print('Intake removed for 90s. Ore unchanged at',stock,flush=True)
        o._send(SURFACE+"s.create_entity{name='pipe',position={273.5,69.5},force='player'}")
        for sec in (120,360,420,600):
            o.advance(60*sec)
            state=read()
            print('+',sec,'s mined',stock-state['ore'],state,flush=True)
            assert state['ore']<stock and state['processed']>0,state
            if state['spinning']==6 and state['stored']>=10 and state['overflow']>0:break
        assert state['spinning']==6 and state['overflow']>0,state
        # Rare U-235 is stochastic. Count only cells actually put into storage.
        if not state['stored']:print('No natural fuel sample reached storage in this window.')


if __name__=='__main__':lab()
