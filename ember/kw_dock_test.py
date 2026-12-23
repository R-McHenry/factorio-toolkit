"""Use an isolated FK world to test the physical spider and its real item request proxy."""
import json
from pathlib import Path

from fk.api import Oracle
from kw_outrider import WORKSHOPS, ROUTE


def test():
    script=Path('kw_dock.lua').read_text()
    assert script.count('game.surfaces.nauvis')==1
    # Run the same actions against a test spider on the oracle surface.
    script=script.replace('game.surfaces.nauvis',"game.get_surface('oracle')")
    for stops in (WORKSHOPS,((12,-24,0),(48,-24,0),(68,-6,0))+ROUTE):
        assert ','.join('{%s,%s}'%(x,y) for x,y,_ in stops) in ''.join(script.split())
    with Oracle(name='kw-dispatch',research='none') as oracle:
        def request(direction):
            result=json.loads(oracle._send("local ARGS={words={'"+direction+"'}}\n"+script))
            print(direction,result,flush=True)
            assert result['dock']==direction
            return result.get('asked') or {}
        oracle._send("""
        local s=game.get_surface('oracle')
        s.request_to_generate_chunks({0,0},7)
        s.force_generate_chunk_requests()
        local spider=s.create_entity{name='spidertron',position={14,4},force='player'}
        spider.entity_label='kit-spider'
        spider.get_inventory(defines.inventory.spider_trunk).insert{name='transport-belt',count=1}
        local function site(name,x,y)
          assert(s.create_entity{name='entity-ghost',inner_name=name,position={x+.5,y+.5},force='player',expires=false})
        end
        -- Both workshop squares see the first two belts and the machine.
        site('transport-belt',-70,56)
        site('transport-belt',-70,57)
        site('assembling-machine-1',-75,54)
        for i=1,11 do site('electric-mining-drill',-157+3*i,71) end
        site('inserter',-89,9)
        site('inserter',48,-24)
        site('small-electric-pole',71,-5)
        rcon.print('loaded')
        """)
        assert request('westWorks')=={'transport-belt':1,'assembling-machine-1':1,'electric-mining-drill':9}
        assert not request('westWorks')
        assert request('east')=={'inserter':1,'small-electric-pole':1}
        assert not request('east')
        rows=json.loads(oracle._send("""
        local s=game.get_surface('oracle')
        local proxies=s.find_entities_filtered{type='item-request-proxy'}
        assert(#proxies==1)
        local totals,used={},{}
        for _,p in pairs(proxies[1].insert_plan) do
          for _,v in pairs(p.items.in_inventory) do
            assert(v.inventory==defines.inventory.spider_trunk and not used[v.stack])
            used[v.stack]=true
            totals[p.id.name]=(totals[p.id.name] or 0)+(v.count or 1)
          end
        end
        rcon.print(helpers.table_to_json(totals))
        """))
        assert rows=={'transport-belt':1,'assembling-machine-1':1,'electric-mining-drill':9,
                      'small-electric-pole':1,'inserter':1},rows
        # Existing requests survive another visit. Only new item types get slots.
        assert request('shuttle')=={'splitter':1}
        # Recreate the first reload with one recovered machine already aboard.
        oracle._send("""
        local s=game.get_surface('oracle')
        s.find_entities_filtered{type='item-request-proxy'}[1].destroy()
        local spider=s.find_entities_filtered{name='spidertron'}[1]
        spider.get_inventory(defines.inventory.spider_trunk).insert{name='assembling-machine-1',count=1}
        rcon.print('ready')
        """)
        assert request('shops')=={'assembling-machine-1':9,'transport-belt':169,
                                  'electric-mining-drill':3,'splitter':1}
        assert not request('shops')
        oracle._send("""
        local s=game.get_surface('oracle')
        s.find_entities_filtered{type='item-request-proxy'}[1].destroy()
        rcon.print('ready')
        """)
        assert request('foundry')=={'assembling-machine-1':9,'transport-belt':169,
                                    'electric-mining-drill':12,'splitter':1}
        assert request('pit')=={'small-electric-pole':19,'inserter':24}
        assert not request('pit')
        oracle._send("""
        local s=game.get_surface('oracle')
        s.find_entities_filtered{type='item-request-proxy'}[1].destroy()
        rcon.print('ready')
        """)
        assert request('pit')=={'assembling-machine-1':2,'transport-belt':169,
                                'electric-mining-drill':12,'splitter':1,
                                'small-electric-pole':19,'inserter':24}
        print('One proxy with distinct slots. Overlaps, unreachable ghosts, drill cap and repeat loads checked.')


if __name__=='__main__':
    test()
