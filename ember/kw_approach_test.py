"""Challenge the two approaches in an isolated Oracle with the measured opening load."""
from fk.api import Oracle,read_layout
from pathlib import Path
import json,re

def build():
    from spine_build import Parts
    p=Parts()
    p.put('gun-turret',-76,-2)
    p.put('gun-turret',-74,-2)
    p.save('kw_sentry_bank')
    p=Parts()
    p.put('gun-turret',0,0)
    p.save('kw_sentry')
    p=Parts()
    for x in range(-78,-72):
        for y in range(-6,0):
            if x in (-78,-73) or y in (-6,-1):p.put('pipe',x,y)
    # Second layer faces incoming groups. Leave the back row open for the furnace belt.
    for y in range(-7,1):
        p.put('pipe',-79,y)
    for x in range(-78,-73):
        p.put('pipe',x,-7)
    p.save('kw_sentry_pipe')

def fixture(guns):
    plan=Path('kilnway.plan').read_text()
    factory=read_layout('forge2west.fkp')
    extra=[]
    count=0
    for label in ('westGuard','ridgeGuard','highGuard','bankWall'):
        name,i,j=re.search(label+r': paste (\w+\.fkp) @(-?\d+),(-?\d+)',plan).groups()
        dx,dy=int(i),int(j)
        stamp=read_layout(name)
        for e in stamp.entities.values():
            x,y=stamp.xy(e)
            if e.name=='gun-turret':
                if count>=guns:continue
                assert f' in @{x+dx},{y+dy}' in plan
                count+=1
            extra.append(factory.entity('guard'+str(len(extra)),e.name,x+dx,y+dy))
    assert count==guns
    return factory.with_entities(add=extra)

LUA="""local s=game.get_surface('oracle')
local f=game.forces.oracle
local function read()
 local out={enemies=s.count_entities_filtered{type='unit',force='enemy'},guns={},plant=0,pipes=s.count_entities_filtered{name='pipe',force=f}}
 for _,e in pairs(s.find_entities_filtered{force=f}) do
  if e.type=='ammo-turret' then
    out.guns[e.position.x..','..e.position.y]={ammo=e.get_item_count('firearm-magazine'),hp=e.health}
  elseif e.type=='furnace' or e.type=='transport-belt' then out.plant=out.plant+1 end
 end
 rcon.print(helpers.table_to_json(out))
end
"""

def exercise(game,site,wave,count):
    if site is not None:
        game.paste(site)
        game.advance(60)
    start=game._send(LUA+"""
for _,e in pairs(s.find_entities_filtered{force=f,type='ammo-turret'}) do
 e.insert{name='firearm-magazine',count=e.position.y==-2 and 12 or 10}
end
read()""")
    before=json.loads(start)
    assert before['plant']>0 and len(before['guns'])>=3,before
    print('Start',wave,count,before,flush=True)
    # Simulate attack groups on the ground, with normal collision and targeting.
    x,y,a,b=(-150,-11,-59,6) if wave=='bank' else (-112,-54,-36,-16)
    first=json.loads(game._send(LUA+f"""
for i=1,{count} do
 local p=s.find_non_colliding_position('small-biter',{{{x}+i%6,{y}+math.floor(i/6)}},10,.5)
 local u=s.create_entity{{name='small-biter',force='enemy',position=p}}
 u.commandable.set_command{{type=defines.command.attack_area,destination={{{a},{b}}},radius=12,distraction=defines.distraction.by_enemy}}
end
read()"""))
    assert first['enemies']==count,first
    game.advance(45*60)
    after=json.loads(game._send(LUA+'read()'))
    print('After',wave,after,flush=True)
    return after['enemies']==0 and after['plant']==before['plant'] and len(after['guns'])==len(before['guns'])

def run():
    results=[]
    for wave,count,guns in [('bank',50,3),('ridge',36,3)]:
        with Oracle(name='kw-watch-'+wave,research='none') as game:
            results.append(exercise(game,fixture(guns),wave,count))
    # Consecutive attacks share guns and barrier damage. Reload once per
    # wave from a supplied magazine stock without repairing buildings.
    with Oracle(name='kw-watch-relief',research='none') as game:
        for i in range(3):
            ok=exercise(game,fixture(4) if i==0 else None,'bank',64)
            results.append(ok)
            if not ok:break
    assert all(results),results

if __name__=='__main__':
    import sys
    if '--build' in sys.argv:build()
    else:run()
