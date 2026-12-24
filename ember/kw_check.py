"""Check cross-module footprints against the compiled bus, ore survey and cliff line."""
from spine_check import verify
from fk.api import Catalog,read_layout
import json
from pathlib import Path
from sb_site import load_site
from collections import Counter
cat=Catalog.load()
cells={}
_,record=load_site('kw_defend132')
observed={(x,y):n for x,y,n in record}
# The new layout replaces the old future academy relay.
relays={p for p,n in observed.items() if n=='roboport'}-{(135,129)}
spine_poles=set()
science='kw_academy kw_firebox_brick kw_firebox_transfer kw_firebox_tail kw_firebox_press kw_metalway_pack kw_violet12_feed kw_air12_feed kw_chip12_acid kw_chip12_red kw_blue_assembly kw_air12 kw_goldfeed kw_violet12 kw_gold12_relay kw_gold12'.split()
flight=['kw_flightpath_'+tag for tag in ('metal','stock','wire','paving','refine','ramp','hoses','docks')
        if 'paste kw_flightpath_'+tag+'.fkp ' in Path('kilnway.plan').read_text()]
for name,kind,pos,d,attrs,foot in verify(expansion=True):
    if kind=='roboport':relays.add(pos)
    if kind=='small-electric-pole':spine_poles.add(pos)
    for q in foot:cells[q]=name
rows=[json.loads(l) for l in Path('../.game/ember/plays/kw_switch124.jsonl').open() if 'kw_range.lua' in l and 'hostiles' in l]
survey=json.loads(rows[-1]['changed']['lines'][0])
ore={(x,y) for x,y,_ in survey['ore']}
wet=set(map(tuple,survey['wet']))
if 'kw_ignition_core.fkp' in Path('kilnway.plan').read_text():flight.append('kw_ignition_core')
copper='kw_headwater_copper' if 'kw_headwater_copper.fkp' in Path('kilnway.plan').read_text() else 'kw_ridge_south'
for stem in science+flight+[copper]+'kw_ridge_north reachn3 kw_cargo_ground kw_alloy_row kw_ore_service kw_chip_assembly kw_propellant kw_chipfeed kw_berth kw_orebridge kw_ridgeway kw_leach_line kw_leach_mine kw_fuelbank kw_fuelout kw_lakeside_shop kw_lakeside kw_lakeside_concrete kw_flightstores kw_sortie_point kw_sortie_tip kw_sortie_scout kw_sortie_near kw_sortie_watch kw_sortie_height kw_sortie_east kw_sortie_screen kw_wave_far kw_screen kw_eastguard'.split():
    l=read_layout(stem+'.fkp')
    for e in l.entities.values():
        if e.name=='roboport':relays.add(l.xy(e))
        if e.name=='electric-mining-drill' and stem=='kw_leach_mine':
            x,y=l.xy(e)
            assert sum((i,j) in ore for i in range(x-2,x+3) for j in range(y-2,y+3))>=15
        for q in l.cells(cat,e):
            x,y=q
            if stem in science:assert q not in observed,(stem,q,observed.get(q))
            if q in cells:raise ValueError((stem,e.name,q,cells[q]))
            if q in wet or any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in survey['cliffs']):raise ValueError(('terrain',q))
            cells[q]=stem
    print(stem,len(l.entities),'clear')

# Check real copper connectivity inside each new block and all manual junctions.
import re,math
from collections import defaultdict
poles=set()
links=defaultdict(set)
loads=[]
def join(a,b):
    assert math.dist(a,b)<=7.5,(a,b)
    links[a].add(b)
    links[b].add(a)
for stem in science+flight+'kw_masonry_kiln kw_cargo_ground kw_alloy_row kw_ore_service kw_chip_assembly kw_propellant kw_berth kw_orebridge kw_ridgeway kw_leach_line kw_leach_mine kw_fuelbank kw_fuelout kw_lakeside_shop kw_lakeside kw_lakeside_concrete kw_flightstores kw_sortie_point kw_sortie_tip kw_sortie_watch kw_sortie_height'.split():
    l=read_layout(stem+'.fkp')
    for e in l.entities.values():
        if e.name=='small-electric-pole':poles.add(l.xy(e))
        if 'inserter' in e.name or e.name in ('electric-mining-drill','centrifuge','pump','assembling-machine-2','chemical-plant','oil-refinery','rocket-silo','roboport','steam-turbine'):
            loads.append((e.name,l.xy(e),l.cells(cat,e)))
    for w in l.wires:
        if w.colour=='copper':join(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))
# The belt-fed brick press also taps the independently verified arm workshop.
armstamp=next(n for n in ('kw_armworks','kw_stores_arms','kw_crate_arm','kw_armwing') if f'paste {n}.fkp ' in Path('kilnway.plan').read_text())
arms=read_layout(armstamp+'.fkp')
assert any(e.name=='small-electric-pole' and arms.xy(e)==(103,64) for e in arms.entities.values())
live=spine_poles|{(103,64),(85,21)}|{(64,-14),(69,7),(25,-167),(19,-213),(25,-201),(225,-19)}
# Ring roots and the complete return path are independently checked below.
local_wires=Path('kilnway.plan').read_text().split('# Four connected mine rows.')[0]
for vals in re.findall(r'wire @(-?\d+),(-?\d+) small-electric-pole @(-?\d+),(-?\d+) small-electric-pole copper',local_wires):
    x,y,i,j=map(int,vals)
    if (x,y) in poles or (i,j) in poles:
        assert {(x,y),(i,j)}<=live|poles,(x,y,i,j)
        join((x,y),(i,j))
for _ in poles:live.update(q for v in tuple(live) for q in links[v])
assert not poles-live,poles-live
coverage={(x+i,y+j) for x,y in live for i in range(-2,3) for j in range(-2,3)}
missing=[(k,p) for k,p,f in loads if not set(f)&coverage]
assert not missing,missing
print('Power coverage checked for',len(loads),'new loads')

# Construction and the science output chests must share the starter network.
spec=cat.entity('roboport')
radius=spec['logistic_radius']
def distance(p,q):return max(abs(i-j) for i,j in zip(p,q))
linked={(8,8)}
while True:
    more={p for p in relays-linked if any(distance(p,q)<=2*radius for q in linked)}
    if not more:break
    linked.update(more)
for stem in science:
    l=read_layout(stem+'.fkp')
    for e in l.entities.values():
        limit=radius if e.name=='storage-chest' or 'logistic_condition' in dict(e.attrs) else spec['construction_radius']
        assert min(distance(l.xy(e),q) for q in linked)<=limit,(stem,e.name,l.xy(e))
print('Construction reach, launch stock controls and science bin coverage OK')

# Compare actual machine centres across modules. Moving a whole column is fine.
def check_axis(stems,expected):
    centres=[]
    for stem in stems.split():
        layout=read_layout(stem+'.fkp')
        for e in layout.entities.values():
            if e.name in ('assembling-machine-2','chemical-plant'):
                centres.append((*layout.xy(e),dict(e.attrs)['recipe']))
    assert Counter(recipe for _,_,recipe in centres)==expected,(stems,centres)
    xs={x for x,_,recipe in centres if recipe!='rail'}
    rails=[(x,y) for x,y,recipe in centres if recipe=='rail']
    if rails:assert sorted(rails)==sorted((x-4,y) for x,y,r in centres if r=='production-science-pack')
    assert len(xs)==1,('misaligned machines',stems,centres)
    print(stems,'x',next(iter(xs)),len(centres),'centres aligned')
    return sorted(y for _,y,r in centres if r.endswith('science-pack'))
check_axis('kw_air12_feed kw_air12',{'battery':4,'electric-engine-unit':6,'flying-robot-frame':12})
yellow=check_axis('sb_structures kw_gold12',{'low-density-structure':8,'utility-science-pack':12})
purple=check_axis('sb_modules kw_violet12_feed kw_violet12',{
    'speed-module':1,'productivity-module':3,'electric-furnace':4,'iron-stick':3,
    'rail':12,'production-science-pack':12})
assert yellow==purple,('science rows',yellow,purple)

# The early shops intersect the starter at their material taps. Compare the
# three construction phases against all the other occupied cells in this plan.
from kw_armfeed import check as check_spur
from kw_armwing import check as check_arms, STEMS as ARM_STEMS
from kw_speed import check as check_belts, STEMS as BELT_STEMS, plan as belt_orders
from kw_prime import check as check_supply

check_spur()
check_supply()
check_arms()
check_belts()
plan=Path('kilnway.plan').read_text()
workshops=('kw_armfeed','kw_armbin','kw_prime',armstamp,*ARM_STEMS[1:],*BELT_STEMS)
for stem in workshops:
    l=read_layout(stem+'.fkp')
    for e in l.entities.values():
        for q in l.cells(cat,e):
            assert q not in cells, (stem,e.name,q,cells.get(q))
            cells[q]=stem
    print(stem,len(l.entities),'clear')
if 'ironShare:' in plan:
    from kw_share import check as check_share
    assert {q for q in check_share() if q in cells} == {(97,60),(100,60)}
    assert 'decon 97,60,97,60' in plan and 'decon 100,60,100,60' in plan
if 'speedBlue:' in plan:
    assert belt_orders() in plan, 'The upgrade orders differ from the tested belt module'
    for stem in workshops:
        if stem == 'kw_prime' and 'primeCore:' in plan:
            # Preserve the complete workshop check, including every pickup and filter.
            from collections import Counter
            def parts(name):
                l=read_layout(name+'.fkp')
                return Counter((l.xy(e),e.name,l.dir(e),e.attrs) for e in l.entities.values())
            split=['kw_techfeed_core','kw_techfeed_prime']
            assert all(plan.count('paste '+n+'.fkp ')==1 for n in split)
            assert parts(stem)==parts(split[0])+parts(split[1])
            assert 'paste kw_prime.fkp ' not in plan
        else:
            assert plan.count('paste '+stem+'.fkp ')==1, stem
    print('Construction workshop placement and belt orders OK')

# Each supply line also has to survive adjacent edits and recipe changes.
if 'kw_ore2.fkp' in plan:
    import kw_amspur, kw_bankfeed, kw_cuscale, kw_eastcap, kw_ore2
    kw_amspur.check()
    import kw_firstmill
    kw_firstmill.check(plan)
    stages={stage:read_layout(('kw_eastcap_' if stage=='rest' else 'kw_firstmill_')+stage+'.fkp')
            for stage in ('lead','rest','trunk')}
    for full in (False,True):
        kw_eastcap.check(stages,full)
    kw_ore2.check()
    import kw_ridge, kw_sortie, kw_branches, kw_sour, kw_leach
    kw_branches.check()
    if 'kw_ignition_kit.fkp' in plan:
        import kw_ignition_kit
        kw_ignition_kit.check_bill(plan)
    else:
        # Check both loads of the shared oil press against the live recipe costs.
        oil=plan[plan.index('  carry steel-plate 25 in @189,88'):].split('\n]')[0]
        pumps,refineries=oil.split('  changeover: recipe @189,88 assembling-machine-2 oil-refinery')
        assert 'when finished @189,88 >= 5' in pumps
        for orders,recipe,count in ((pumps,'pumpjack',5),(refineries,'oil-refinery',6)):
            for slot,ing in enumerate(cat.recipe(recipe)['ingredients']):
                assert f"carry {ing['name']} {ing['amount']*count} in @189,88 --slot {slot}" in orders
        if 'kw_flightpath_refine.fkp' in plan or 'kw_ignition_core.fkp' in plan:
            refill=refineries.split('  when made oil-refinery >= 7')[1]
            for slot,ing in enumerate(cat.recipe('oil-refinery')['ingredients']):
                assert f"carry {ing['name']} {ing['amount']*3} in @189,88 --slot {slot}" in refill
    kw_sour.check()
    kw_leach.check()
    leach=kw_leach.orders()
    if 'kw_flightpath_refine.fkp' in plan or 'kw_ignition_core.fkp' in plan:
        leach=leach.replace('done batteryLine and done processors','done batteryLine and done chipAcid')
        leach=leach.replace('when built midFluidHandling and have engine-unit >= 1 and have steel-plate >= 1 and have pipe >= 1','when built midFluidHandling')
    # The separate ore bridge, resin stock and starter pump orders can
    # run between mining, supplying acid and loading the mall pump press.
    for block in re.findall(r'^\[\n.*?^\]',leach,re.M|re.S):
        assert plan.count(block)==1,block
    assert plan.count('paste kw_orebridge.fkp ')==1
    assert 'cellshop: paste kw_fuelout.fkp' in plan and 'carry iron-plate 100 in @443,56' in plan
    for fragment in ('kw_swarm.inc','kw_sortie.plan'):
        assert Path(fragment).read_text().strip() in plan, fragment
    kw_ridge.check()
    kw_sortie.check()
    kw_cuscale.iron_branch()
    kw_bankfeed.check()
    for stem in ('kw_firstmill_trunk','kw_firstmill_lead','kw_eastcap_rest','kw_orepair',
                 'kw_ore2','kw_yard_mill','kw_bankfeed','kw_banktaps','kw_amspur',
                 'kw_shopfeed','kw_portworks','kw_pressarms','kw_cuscale_split','kw_cuscale_bin'):
        assert plan.count('paste '+stem+'.fkp ')==1,stem
    def outlet_set(stem):
        l=read_layout(stem+'.fkp')
        return Counter((e.name,l.xy(e),l.dir(e),e.attrs) for e in l.entities.values())
    # One salvaged requester now supplies the remote port press.
    old=outlet_set('kw_presscap')
    moved=next(key for key in old if key[:2]==('requester-chest',(-1,-1)))
    del old[moved]
    # The starter works on the yellow arm. Upgrade with a spare after AM2s ship.
    assert 'when built pressArms and have fast-inserter >= 3' in plan
    assert 'upgrade @3,0 inserter fast-inserter' in plan
    assert old==outlet_set('kw_pressarms')+outlet_set('kw_shopfeed')
    assert ('requester-chest',(-19,53),*moved[2:]) in outlet_set('kw_portworks')
    assert 'paste kw_firstore.fkp' not in plan
    assert 'when built steelrow' not in plan, 'The iron bypass replaces two tiles of steelrow'
    assert 'when made steel-furnace >= 148' in plan
    print('Iron and copper routes and bank inputs OK')

# Verify local interfaces as well as the global footprint above.
from kw_air12 import verify as verify_frames
from kw_air12 import supported
import kw_boulevard, kw_chip12, kw_yard, kw_labline, kw_fleet, kw_petrol
import kw_generation, kw_frontier_east, kw_basin, kw_eastmill
from fk.api import force
force(research="none")
for module in (kw_boulevard,kw_chip12,kw_yard,kw_labline,kw_fleet,kw_petrol,kw_frontier_east,kw_basin,kw_eastmill):
    module.check()
import kw_firebox,kw_cast,kw_highiron,kw_ferrous,kw_coke,kw_metalway,kw_productivity,kw_sprint
for module in (kw_firebox,kw_cast,kw_highiron,kw_ferrous,kw_coke,kw_metalway,kw_sprint):
    module.check()
kw_productivity.check('kw_wave187')
import kw_crate
kw_crate.check()
import kw_cargo
kw_cargo.check()
import kw_westfuel, kw_steamfeed, kw_masonry, kw_westmill
for module in (kw_westfuel,kw_steamfeed,kw_masonry,kw_westmill):
    module.check()
import kw_rim,kw_relayworks,kw_ordnance,kw_rivet
assert kw_rim.compile_rim() in plan
import kw_foundryarms,kw_airlift,kw_inland
kw_foundryarms.check()
import kw_nearstone,kw_pitstart
kw_pitstart.check()
# Run the original AM2 input while the neighbouring cable bench makes a tank.
assert 'recipe @4,2 assembling-machine-1 storage-tank' not in plan
assert plan.index('recipe @8,2 assembling-machine-1 storage-tank') < plan.index('recipe @8,2 assembling-machine-1 copper-cable')
assert plan.index('when have assembling-machine-2 >= 12 and have inserter >= 4') < plan.index('decon 3,0,3,0')
assert plan.index('recipe @4,2 assembling-machine-1 assembling-machine-2')<plan.index('pressArms:')
assert 'forge2hand.fkp' not in plan
assert plan.count('decon 3,0,3,0')==1 and plan.index('decon 3,0,3,0')<plan.index('pressArms:')
kw_nearstone.check(plan)
import kw_twintap,kw_stonepress
kw_twintap.check()
kw_stonepress.check()
kw_airlift.check(plan)
assert kw_inland.compile_routes() in plan
assert plan.startswith('from steady50_ninety\n') and plan.rstrip().endswith(')\nend 240m')
# Western coverage has to precede the two northern pairs.
assert plan.index('westGuard:') < plan.index('bankWall:') < plan.index('ridgeGuard:') < plan.index('innerGuard:') < plan.index('northGuard:')
from kw_approach_test import fixture as guarded_bank
from kw_rim import existing,reach
field,ports=existing()
assert (-56,41) in ports and (-33,34) not in ports
bank=guarded_bank(4)
cover={}
for e in bank.entities.values():
    for q in bank.cells(cat,e):
        assert q not in cover,(q,cover.get(q))
        cover[q]=e.name
        assert reach(q,(-33,34)) and reach(q,(-56,41)),q
assert sum(n=='pipe' for n in cover.values())==33
assert sum(n=='gun-turret' for n in cover.values())==16
assert all(field[q]==n for q,n in cover.items() if n in ('pipe','gun-turret'))
assert 'when have stone-furnace >= 5' not in plan
kw_ordnance.check()
if 'kw_stores_shop.fkp' in plan:
    import kw_stores
    kw_stores.check(plan)
kw_relayworks.check()
kw_rivet.check()
assert kw_rivet.orders() in plan
kw_generation.check_shop()
kw_generation.check_plant()
verify_frames()
assert math.isclose(supported("kw_violet12","Production12")["production-science-pack"],540/7)
print('Expansion and 12+12 science checked')

# Shared stores
