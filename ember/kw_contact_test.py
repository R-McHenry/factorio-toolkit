"""Recreate the three five-hour contact sites in the FK lab.

Positions are integer tiles from the 300 minute surveys. Use the same
roboport approach and the surviving friendly minefields. These are local
combat tests with fresh squads, not copies of the entire campaigns.
"""
import json
from fk.api import Oracle,read_layout
from kw_cleanup_test import patrol_text
from kw_fights import follow
from dataclasses import replace
import re
from pathlib import Path

# kw_orebridge300 in the west and kw_ironshield300 along the ridge and east.
PORTS=[(-166,-285),(49,-248),(414,-125)]
WEST=[(-188,-284),(-189,-282),(-189,-283),(-189,-287),(-190,-281),(-190,-282),
      (-190,-284),(-190,-287),(-190,-288),(-190,-289),(-191,-288),(-191,-289),
      (-192,-282),(-192,-288),(-192,-289),(-192,-290),(-193,-281),(-193,-288),
      (-194,-281),(-194,-282),(-194,-288),(-195,-282),(-195,-288),(-196,-283),
      (-196,-284),(-196,-287),(-196,-288),(-197,-283),(-197,-284),(-197,-285),
      (-197,-286),(-197,-287),(-197,-288),(-198,-285),(-198,-286)]
RIDGE=[(79,-251),(79,-252),(79,-253),(80,-252),(80,-253),(86,-250),
       (87,-251),(87,-252),(87,-253),(89,-251),(92,-247),(92,-248),
       (92,-249),(92,-251),(92,-252),(93,-251),(93,-252),(94,-252),(94,-253),(95,-253)]


def fixture():
    site=read_layout('kw_bankfeed.fkp')
    parts=[]
    for name,coords in [('roboport',PORTS),('land-mine',WEST+RIDGE)]:
        for x,y in coords:parts.append(site.entity('field'+str(len(parts)),name,x,y))
    return replace(site,entities={e.key:e for e in parts},wires=())


def test():
    for path in ('kilnway.plan','kilnway-open.plan'):
        s=Path(path).read_text()
        assert 'on perimeter repeat 15s when research land-mine do game --file kw_patrol.lua' in s
        lines=s.splitlines()
        waves=[lines[i-1] for i,l in enumerate(lines) if re.match(r'  (\w+Wave|raid\w+): paste ',l)]
        assert len(waves)==12
        for gate in waves:
            assert ' or ' not in gate and int(re.search(r'robots construction idle >= (\d+)',gate)[1])>=50,gate
    patrol=patrol_text()
    with Oracle(name='kw-contacts',research='none') as lab:
        field=lab.paste(fixture())
        print('Three ports and 55 mines',field.revived,'dark',field.dark,flush=True)
        lab.advance(1200)
        ready=json.loads(lab._send("""local s=game.get_surface('oracle')
local f=game.forces.oracle
f.technologies['land-mine'].researched=true
local r={squads=0,mines=0,damage=f.get_ammo_damage_modifier('landmine')}
for _,p in pairs(s.find_entities_filtered{name='roboport',force=f}) do
 local q=p.position
 local c=s.create_entity{name='storage-chest',force=f,position={q.x+4.5,q.y+4.5}}
 r.mines=r.mines+c.insert{name='land-mine',count=600}
 r.squads=r.squads+p.get_inventory(defines.inventory.roboport_robot).insert{name='construction-robot',count=120}
end
rcon.print(helpers.table_to_json(r))"""))
        assert ready==dict(squads=360,mines=1800,damage=0),ready
        lab.advance(120)
        n=lab._send("""local s=game.get_surface('oracle')
local n=0
for _,xy in ipairs{{-180,-277},{92,-257},{462,-107},{469,-104},{-179,-287,'biter-spawner'}} do
 local e=s.create_entity{name=xy[3] or 'small-worm-turret',force='enemy',position={xy[1]+0.5,xy[2]+0.5}}
 if e then n=n+1 end
end
rcon.print(n)""")
        assert int(n)==5,n
        def alive():
            return int(lab._send("""local s=game.get_surface('oracle')
local total=0
for _,net in pairs(game.forces.oracle.logistic_networks[s.name] or {}) do total=total+net.all_construction_robots end
rcon.print(total)"""))
        rows=[]
        for tick in range(0,360,15):
            action=json.loads(lab._send(patrol))
            rows.append(action)
            left=len(action['worms'])+len(action['nests'])
            if tick==0:
                assert left==5 and action['priority']==1 and action['kind']=='turret',action
            if action['volley'] or not left or tick%60==0:
                print(tick,'s',left,'buildings',action.get('target'),action['volley'],'robots',alive(),flush=True)
            if not left:break
            lab.advance(15*60)
        assert not left,action
        cleared,pending=follow(rows)
        assert not pending and sum(r['worm'] for r in cleared)==4,(cleared,pending)
        assert alive()>=340,alive()


if __name__=='__main__':test()
