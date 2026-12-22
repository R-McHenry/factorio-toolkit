"""Build the forward copper relay with its mine and feed the first two volleys.

Run python -B kw_minepush.py from ember for the in-memory checks. Apply
districts(text) to kw_districts.py, integrated(text) to each plan, and the
five source and compiled files returned by assets() to the military workshop.
"""

from collections import Counter
from contextlib import contextmanager
from io import BytesIO, StringIO
from unittest.mock import patch
from pathlib import Path
import re

from fk.api import Catalog, read_layout, parse_plan

TAP = """# Empty the western circuit press while its output chest is being built.
on chargeBoards repeat 15s when time >= 100m and time < 135m and done robotBoards and finished @-8,40 >= 3 and finished @-4,-42 < 4 and have electronic-circuit < 20 do carry electronic-circuit 4 out @-8,40
"""

# The west half alone can put 80 mines into circulation. The two chemical
# plants hand explosives to paired west and east assemblers. Each assembler
# can start independently of the central requester and its steel feeders.
PRIME = """  # Seed both plants directly for 32 batches before the shared store takes over.
  carry sulfur 16 in @4,-45 --slot 1
  carry sulfur 16 in @4,-39 --slot 1
  carry coal 16 in @4,-45 --slot 0
  carry coal 16 in @4,-39 --slot 0"""

BOARDS = """  # Release two lots of ten spare boards when the four-plant order is in.
  at 95m15s
  carry electronic-circuit 10 out @7,-1
  at 97m15s
  carry electronic-circuit 10 out @-28,-2
  at 100m
  carry pipe 13 out @7,-1"""

CLAIM = '  northClaim: paste kw_sortie_point.fkp @0,0 ghosts strict\n'
TIE = '  wire @25,-201 small-electric-pole @31,-198 small-electric-pole copper\n'
COPPER = '  plantCopper: paste kw_district_copper.fkp @0,0 ghosts strict\n'


def swap(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


@contextmanager
def preview(files):
    """Compile the rewritten inputs in memory before applying the five files."""
    from builtins import open as disk_open
    from pathlib import Path
    disk_read = Path.read_text
    def read(path, mode='r', *a, **kw):
        if isinstance(path,(str,Path)) and Path(path).name in files and mode in ('r','rb'):
            data = files[Path(path).name]
            return BytesIO(data.encode()) if mode=='rb' else StringIO(data)
        return disk_open(path,mode,*a,**kw)
    def body(path,*a,**kw):
        return files[path.name] if path.name in files else disk_read(path,*a,**kw)
    with patch('builtins.open',read), patch.object(Path,'read_text',body):
        yield


def assets():
    """Move the final two pickups from the belt stamp to the six early arms."""
    from kw_redstock import elaborate,standing_layout,dumps,wires_of
    from dataclasses import replace
    from fk.api import force
    force(research='none')
    cat = Catalog.load()
    direct, belt = 'kw_mineunlock_direct','kw_mineunlock_supply'
    files = {p:Path(p).read_text(encoding='utf8') for p in (direct+'.fk',belt+'.fk',belt+'.ent')}
    if 'import MineIron' not in files[direct+'.fk']:
        files[direct+'.fk'] = ('import MineIron from "kw_minepush_tap.fk"\n' +
            swap(files[direct+'.fk'], 'box (-6,-2) (2,0) {',
                 'box (-7,-2) (3,2) {\n  iron = MineIron @(-7,2)'))
        files[belt+'.ent'] = swap(files[belt+'.ent'], 'inserter 0,0 S\ninserter 10,0 S\n', '')
        for x in (0,10):
            files[belt+'.fk'] = swap(files[belt+'.fk'], f'iron-plate @({x},0,n)', f'iron-plate @({x},1,n)')
    with preview(files):
        for n in (belt,direct):
            l = standing_layout(elaborate(n+'.fk'))
            files[n+'.fkp'] = dumps(replace(l,wires=tuple(wires_of(l,cat))),cat)
    return files


def districts(text):
    """Give the three copper relays one forward extension in the same order."""
    if re.search(r"\bplantCopper northClaim\b",text):
        return text
    return swap(text, " east2 plantCopper'", " east2 plantCopper northClaim'")


def integrated(text):
    # Move the one relay and the tie owned by its district. The reference
    # plan already orders the same two items immediately after n3.
    if COPPER in text and COPPER+CLAIM not in text:
        text = swap(text, CLAIM, '')
        text = swap(text, TIE, '')
        text = swap(text, COPPER, COPPER+CLAIM)
        end = text.index('\n]', text.index(COPPER))
        text = text[:end+1] + TIE + text[end+1:]
    if TAP in text:
        return text
    assert 'chargeBoards' not in text
    text = re.sub(r'  at 99m\n(?=  chargeTools:)', '  at 94m40s\n', text)
    text = swap(text, """  # Draw the spare stock before underground pipe and storage orders.
  at 100m
  carry pipe 13 out @7,-1
  carry electronic-circuit 10 out @7,-1""", BOARDS)
    # No need to wait for a storage chest before priming chemical recipes.
    line = '  recipe @4,-39 chemical-plant explosives'
    text = swap(text, line, line+'\n'+PRIME)
    for x,n in [(0,10),(8,6)]:
        last = f'  recipe @{x},-39 assembling-machine-2 land-mine'
        text = swap(text, last, last+f'\n  carry steel-plate {n} in @{x},-45 --slot 0\n  carry steel-plate {n} in @{x},-39 --slot 0')
    text = swap(text, '  when built blastStore\n', '''  when built blastStore
  # The permanent requests take over after the first field stock or on late starts.
  when made land-mine >= 80 or time >= 142m
''')
    text = text.replace('on plantPickup repeat 30s when time < 128m and done kilnPair',
                        'on plantPickup repeat 30s when time < 142m and done kilnPair and ghosts chemical-plant >= 1')
    text = text.replace('on minePickup repeat 20s when research land-mine and finished @0,-45 >= 1 and have land-mine < 200',
                        'on minePickup repeat 20s when research land-mine and finished @0,-45 >= 1 and made land-mine < 200')
    i = text.rindex('\n)\nend ')
    return text[:i] + '\n' + TAP + text[i:]


def check_supplies(plan, cat):
    """Check slots from this installation's recipe data and both transfer pairs."""
    plants = ((4,-45),(4,-39))
    assembler = {(x,y) for x in (0,8) for _,y in plants}
    by_machine = Counter()
    for name,n,x,y,k in re.findall(r'carry ([\w-]+) (\d+) in @(-?\d+),(-?\d+) --slot (\d+)',plan):
        q = (int(x),int(y))
        if q not in plants and q not in assembler:
            continue
        recipe = 'explosives' if q in plants else 'land-mine'
        item = cat.recipe(recipe)['ingredients'][int(k)]
        assert name == item['name']
        assert plan.index('recipe @'+x+','+y+' ') < plan.index('carry '+name+' '+n+' in @'+x+','+y+' --slot ')
        by_machine[q,name] += int(n)
    blast, mine = (cat.recipe(n) for n in ('explosives','land-mine'))
    assert {a['name']:a['amount'] for a in mine['ingredients']} == {'steel-plate':1,'explosives':2}
    assert {a['name']:a['amount'] for a in blast['ingredients']} == {'coal':1,'sulfur':1,'water':10}
    assert blast['products'][0]['amount']==2 and mine['products'][0]['amount']==4
    for q in plants:
        y = q[1]
        assert by_machine[q,'coal'] == by_machine[q,'sulfur'] == 16
        assert by_machine[(0,y),'steel-plate'] == 10 and by_machine[(8,y),'steel-plate'] == 6
    for stem,x,d in [('kw_ordnance_west',2,4),('kw_ordnance_east',6,12)]:
        l = read_layout(stem+'.fkp')
        cells = {l.xy(e):(e.name,l.dir(e) or 0) for e in l.entities.values()}
        for _,y in plants:
            assert cells[x,y]==('inserter',d)
    assert 'request @4,-42 requester-chest coal=64 sulfur=36 steel-plate=48' in plan
    assert 'on perimeter repeat 90s when research land-mine do game --file kw_patrol.lua' in plan
    assert plan.count('carry electronic-circuit 10 out @7,-1') == 1
    assert plan.count('carry electronic-circuit 10 out @-28,-2') == 1


def check(plan,cat):
    plan = integrated(plan)
    assert integrated(plan) == plan
    parse_plan(plan)
    check_supplies(plan,cat)
    from kw_westbelts import compile_site
    direct, line, tap = (compile_site(cat,False,n) for n in
                        ('kw_mineunlock_direct','kw_mineunlock_supply','kw_minepush_tap'))
    pickups = {tap.xy(e) for e in tap.entities.values()}
    assert pickups == {(36,18),(46,18)}
    assert len(direct.entities)==6 and len(line.entities)==53
    early = {direct.xy(e):(e.name,direct.dir(e)) for e in direct.entities.values()}
    late = {line.xy(e):e.name for e in line.entities.values()}
    assert not set(early).intersection(late)
    assert all(early[p]==('inserter',8) and late[p[0],19]=='transport-belt' for p in pickups)
    assert plan.index('grayTransfers:') < plan.index('studyBoost:')
    # The forward port is reachable from n3 and covers all 50 sites in the first volley.
    assert plan.count(CLAIM)==plan.count(TIE)==1
    if COPPER in plan:
        first=plan.index(COPPER)
        assert plan.index('plantWorks:') < first < plan.index(CLAIM) < plan.index(TIE) < plan.index('\n]',first)
        assert plan.index(TIE) < plan.index('plantIndustry:')
    post,near=(read_layout('kw_sortie_'+n+'.fkp') for n in ('point','near'))
    port = next(post.xy(e) for e in post.entities.values() if e.name=='roboport')
    r = cat.entity('roboport')
    assert max(abs(x-y) for x,y in zip(port,(22,-170)))<=2*r['logistic_radius']
    sites = {near.xy(e) for e in near.entities.values() if e.name=='land-mine'}
    reach = r['construction_radius']
    assert len(sites)==50 and all(-reach<=a-b<reach for q in sites for a,b in zip(q,port))
    print('Six early arms, supplies for 128 mines, all 50 northern placements in reach.')


if __name__ == '__main__':
    import kw_districts as kd
    cat=Catalog.load()
    files = assets()
    def geometry():
        return Counter((l.xy(e),e.name,l.dir(e)or 0) for n in ('direct','supply')
                       for l in [read_layout('kw_mineunlock_'+n+'.fkp')] for e in l.entities.values())
    before=geometry()
    with preview(files):
        assert before == geometry() and files==assets()
        for p in ('kilnway.plan','kilnway-open.plan'):
            check(Path(p).read_text(encoding='utf8'),cat)
    source = districts(Path('kw_districts.py').read_text(encoding='utf8'))
    assert districts(source)==source
    waves = [(caption,gate,tags+' northClaim' if tags.endswith(' plantCopper') else tags)
             for caption,gate,tags in kd.WAVES]
    with patch.object(kd,'WAVES',waves):
        assert kd.release(kd.compile_zones()) in integrated(Path('kilnway-open.plan').read_text(encoding='utf8'))
        kd.check_priority()
