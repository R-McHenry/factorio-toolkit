"""Exercise actual slot filters, held stock and concurrent FK requests."""
import json
from pathlib import Path

from fk.api import Oracle


def test():
    script=Path('kw_restock.lua').read_text().replace('game.surfaces.nauvis',"game.get_surface('oracle')")
    with Oracle(name='kw-restock',research='none') as world:
        def order(recipe,item,limit,*sites):
            words=[recipe,item,str(limit),*sites]
            payload='local ARGS={words={'+','.join(map(repr,words))+'}}\n'
            return json.loads(world._send(payload+script))['sites']
        world._send("""
        local s=game.get_surface('oracle')
        s.request_to_generate_chunks({0,0},3)
        s.force_generate_chunk_requests()
        local id=defines.inventory.crafter_input
        for i,r in ipairs{'iron-gear-wheel','pipe','engine-unit','inserter','battery','underground-belt','fast-inserter','long-handed-inserter','automation-science-pack'} do
          local name=r=='battery' and 'chemical-plant' or 'assembling-machine-2'
          local e=assert(s.create_entity{name=name,position={i*5+0.5,-4.5},force='player',recipe=r})
          if i==1 then assert(e.get_inventory(id).insert{name='iron-plate',count=7}==7) end
        end
        rcon.print('ready')
        """)
        result=order('iron-gear-wheel','iron-plate',48,'5,-5','10,-5','-16,3')
        assert result['5,-5']['asked']==41 and result['10,-5']['skip']==result['-16,3']['skip']=='machine',result
        assert order('iron-gear-wheel','iron-plate',48,'5,-5')['5,-5']['pending']
        assert order('iron-gear-wheel','iron-plate',12,'5,-5')['5,-5']=={'held':7}
        expected=41
        for i,(recipe,items) in enumerate([
            ('pipe','iron-plate'),('engine-unit','steel-plate'),
            ('inserter','electronic-circuit iron-plate iron-gear-wheel'),
            ('battery','iron-plate copper-plate'),('underground-belt','iron-plate'),
            ('fast-inserter','iron-plate electronic-circuit'),('long-handed-inserter','iron-gear-wheel'),
            ('automation-science-pack','iron-gear-wheel')],2):
            key=f'{i*5},-5'
            for item in items.split():
                row=order(recipe,item,16,key)[key]
                assert row['asked']==16,row
                expected+=16
                assert order(recipe,item,16,key)[key]['pending']
        observed=json.loads(world._send("""
        local count,total=0,0
        for _,p in pairs(game.get_surface('oracle').find_entities_filtered{type="item-request-proxy"}) do
          count=count+1
          local slots={}
          for _,a in pairs(p.insert_plan) do
            for _,v in pairs(a.items.in_inventory) do
              assert(not slots[v.stack])
              slots[v.stack]=true
              total=total+(v.count or 1)
            end
          end
        end
        rcon.print(helpers.table_to_json{count=count,total=total})
        """))
        assert observed==dict(count=9,total=expected),observed
        print('Nine machines, independent ingredients and repeated calls checked.',observed)


if __name__=='__main__':
    test()
