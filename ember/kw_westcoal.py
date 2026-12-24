"""Check the second western fuel supply and follow the coal lane to both rows."""
import json
import re
import sys
from pathlib import Path

from fk.api import Catalog, read_layout, read_reading
from kw_rim import terrain
import kw_westbelts


def check():
    cat = Catalog.load()
    # Use the same compiler and canonical wire check as the adjacent workshop.
    link = kw_westbelts.compile_site(cat, '--build' in sys.argv, 'kw_redpower_coal')
    at = {link.xy(e): e for e in link.entities.values()}
    assert len(at) == 37
    at[-64,54] = at[-63,54]
    assert link.dir(at[-62,57]) == 4 and json.loads(dict(at[-62,57].attrs)['filters']) == [dict(index=1,name='coal')]
    assert link.dir(at[-63,57]) == 12 and not link.dir(at[-64,57])
    arm = at[-62,56]
    assert arm.name == 'inserter' and link.dir(arm) == 4
    assert dict(arm.attrs)['use_filters'] == 'true'
    assert json.loads(dict(arm.attrs)['filters']) == [dict(index=1, name='coal')]
    starter = read_reading('history90_layout.json').layout
    base = {starter.xy(e): e for e in starter.entities.values()}
    assert base[-60,56].name == 'small-electric-pole'
    assert base[-61,56].name == 'transport-belt' and not starter.dir(base[-61,56])
    for x in [-18,-30]:
        assert base[x,62].name == 'inserter' and starter.dir(base[x,62]) == 4
    # The underground-belt extension uses the lower press and the same bin.
    shop = kw_westbelts.compile_site(cat, '--build' in sys.argv, 'kw_westtunnel')
    machines = {shop.xy(e): e for e in shop.entities.values()}
    feed = read_layout('kw_westmill_end.fkp')
    belts = read_layout('kw_westbelts.fkp')
    steel = read_layout('kw_relayworks_steel.fkp')
    upstream = {l.xy(e):e for l in (feed,belts,steel) for e in l.entities.values()}
    assert upstream[-64,60].name == 'underground-belt'
    assert dict(upstream[-70,71].attrs)['recipe'] == 'transport-belt'
    assert upstream[-73,71].name == 'storage-chest'
    assert int(dict(upstream[-73,71].attrs)['bar']) == 16
    rule = json.loads(dict(machines[-73,73].attrs)['circuit_condition'])
    assert (rule['first_signal']['name'], rule['comparator'], rule['constant']) == ('underground-belt', '<', 180)
    for name in ('kilnway-open.plan', 'kilnway.plan'):
        assert '  wire @-73,73 long-handed-inserter @-73,71 storage-chest red' in Path(name).read_text()
    assert dict(machines[-72,75].attrs)['recipe'] == 'underground-belt'
    assert not shop.dir(machines[-64,61]) and not shop.dir(machines[-71,73])
    assert shop.dir(machines[-70,74]) == 4
    assert machines[-73,73].name == 'long-handed-inserter' and shop.dir(machines[-73,73]) == 8
    assert all(shop.dir(machines[-64,y]) == 8 for y in range(62,74))
    assert all(shop.dir(machines[x,74]) == 12 for x in range(-69,-63))
    poles = [(-66,61),(-74,72),(-69,73)]
    assert upstream[-72,69].name == upstream[-66,61].name == 'small-electric-pole'
    assert all(machines[p].name == 'small-electric-pole' for p in poles[1:])
    for e in shop.entities.values():
        for x,y in shop.cells(cat,e):
            assert (x,y) not in at
            at[x,y] = e
        if 'inserter' in e.name or e.name.startswith('assembling-machine'):
            assert any(max(abs(x-i),abs(y-j)) <= 2 for x,y in shop.cells(cat,e) for i,j in poles)
    chunks,blocked,_ = terrain()
    for x,y in at:
        assert (x//32,y//32) in chunks and (x,y) not in blocked
    def clear(l,i,j):
        for e in l.entities.values():
            x,y = l.xy(e)
            if not (-82 <= x+i <= -55 and 46 <= y+j <= 84): continue
            assert not any((x+i,y+j) in at for x,y in l.cells(cat,e)), (l.name,e)
    clear(starter,0,0)
    plan = Path('kilnway.plan').read_text()
    for stem,i,j,tail in re.findall(r'^  \w+: paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if 'on platform' not in tail and stem not in ('kw_redpower_coal','kw_westtunnel'):
            clear(read_layout(stem+'.fkp'),int(i),int(j))
    mix = read_layout('kw_westmill_bridge.fkp')
    bank = {mix.xy(e):e for e in mix.entities.values()}
    assert link.dir(at[-63,56]) == 12
    assert all(not link.dir(at[-64,y]) for y in range(53,57))
    assert all(mix.dir(bank[x,52]) == 12 for x in range(-109,-63))
    assert mix.dir(bank[-112,52])==12 and mix.dir(bank[-112,53])==8
    assert bank[-110,52].name=='splitter' and mix.dir(bank[-110,52])==12
    assert all(mix.dir(bank[x,52])==12 for x in range(-114,-110))
    assert mix.dir(bank[-111,53])==12
    assert all(mix.dir(bank[-115,y])==8 for y in (52,53))
    assert all(mix.dir(bank[x,54]) == 12 for x in range(-116,-114))
    assert all(mix.dir(bank[-117,y]) == 8 for y in (54,55,56,57,61,62,63,64,65))
    assert not set(bank).intersection({(-117,y) for y in (58,59,60)})
    assert mix.dir(bank[-114,52])==12
    for y,side in [(57,'in'),(61,'out')]:
        end=bank[-117,y]
        assert end.name=='underground-belt' and dict(end.attrs)['ug']==side
    assert mix.dir(bank[-109,54]) == 8 and not mix.dir(bank[-109,66])
    print('Split pit coal feeds the west and north. Both iron rows reached. Western tunnel press checked.')


if __name__ == '__main__':
    check()
