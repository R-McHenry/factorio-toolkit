"""Check spatial joins across compiled layouts. Does not assume ghosts are built."""
from pathlib import Path
from math import dist
import re
from fk.api import Catalog, read_layout
from spine_build import BAYS, ROWS

def verify(expansion=False,plan=None):
    if plan is None:plan=Path('kilnway.plan').read_text()
    from kw_stores import alias, canonical
    installed=plan
    plan=canonical(plan)
    cat=Catalog.load()
    names='gantrybridge gt_entry gt_spur gt_east1 gt_east2 kw_east gt_reach kw_poles kw_firsthead kilnway_iron kilnway_copper kilnway_intake kw_refine kw_wells kw_crude kw_poly'.split()
    if 'kw_flightpath_crude.fkp' in plan:
        names[names.index('kw_crude')]='kw_flightpath_crude'
    if 'kw_firstmill_trunk.fkp' in plan:
        from kw_firstmill import REPLACE, PREFIX
        names[names.index('kw_east')]='kw_eastcap_trunk'
        names.extend(['kw_eastcap_lead','kw_eastcap_rest','kw_orepair','kw_firstmill_cross','kw_firstmill_back'])
        names=[PREFIX+REPLACE[s] if s in REPLACE else s for s in names]
    elif 'kw_eastcap_trunk.fkp' in plan:
        names[names.index('kw_east')] = 'kw_eastcap_trunk'
        names.extend(['kw_eastcap_lead','kw_eastcap_rest','kw_orepair'])
    names+=re.findall(r'paste (sb_\w+|kw_bay_(?:power|science)|kw_flightready_\w+|kw_shopline|kw_sour(?:_six)?|kw_flightpath_sour|kw_localsteel|kw_yard_mill|kw_petrol_lane|kw_chip12_spare|kw_alloy_resin|kw_generation_coal)\.fkp',plan)
    for old,new in [('kw_firsthead','kw_headwater_iron'),('kilnway_copper','kw_headwater_mill'),
                    ('kw_refine','kw_ignition_basic')]:
        if new+'.fkp' in plan:names[names.index(old)]=new
    for extra in ('kw_headwater_coal','kw_ignition_reserve'):
        if extra+'.fkp' in plan:names.append(extra)
    names.remove('sb_reserve') # intentional arm replacements
    ports=[tuple(map(int,p)) for p in re.findall(r'paste kw_port.fkp @(\d+),(-?\d+)',plan)]
    cells={}
    parts=[]
    poles=set()
    wires=[]
    loads=[]
    def add(name,layout,dx=0,dy=0):
        def xy(e):
            x,y=e.piece.xy(layout.node)
            return x+dx,y+dy
        for e in layout.entities.values():
            pos=xy(e)
            footprint={(x+dx,y+dy) for x,y in layout.cells(cat,e)}
            row=(name,e.name,pos,e.piece.dir(layout.node) or 0,dict(e.attrs),footprint)
            parts.append(row)
            for p in footprint:
                if p in cells:raise ValueError(('collision',p,cells[p][:3],row[:3]))
                cells[p]=row
            if e.name=='small-electric-pole':poles.add(pos)
            if e.name in ('roboport','oil-refinery','chemical-plant','pumpjack','electric-mining-drill') or 'inserter' in e.name or 'assembling-machine' in e.name:
                loads.append((pos,name,footprint))
        for w in layout.wires:
            if w.colour=='copper': wires.append(tuple(xy(layout.entities[k]) for k in (w.a,w.b)))
    for name in names:
        if name+'.fkp' not in plan:raise ValueError(name)
        add(name,read_layout(alias(name,installed)+'.fkp'))
    if expansion and 'kw_yard_mill' not in names:
        add('kw_yard_mill',read_layout('kw_yard_mill.fkp'))
        wires.append(((123,39),(129,38)))
    for x,y in ports:
        if x<=270:add('relay',read_layout('kw_port.fkp'),x,y)
    for a,b,c,d in re.findall(r'wire @(-?\d+),(-?\d+) small-electric-pole @(-?\d+),(-?\d+) small-electric-pole copper',plan):
        p,q=(int(a),int(b)),(int(c),int(d))
        if p in poles and q in poles:wires.append((p,q))
    # Attachment points on the existing mine and starter power networks.
    live={(79,21),(48,44),(43,56),(6,-22)}
    for p,q in wires:
        if dist(p,q)>7.5:raise ValueError(('pole spacing',p,q))
    for _ in range(len(poles)):
        old=len(live)
        for p,q in wires:
            if p in live or q in live:live.update([p,q])
        if len(live)==old:break
    coverage={(x+i,y+j) for x,y in live for i in range(-2,3) for j in range(-2,3)}
    # Medium poles recorded in the starter district by the in-game read.
    for a,b in ((5,7),(-12,4),(-8,5)):
        coverage.update((a+i,b+j) for i in range(-3,4) for j in range(-3,4))
    for pos,name,footprint in loads:
        if not footprint&coverage:raise ValueError(('unpowered',pos,name))
    # Roboport logistics is a 50 by 50 square. Construction range is larger.
    relays={pos for _,kind,pos,*_ in parts if kind=='roboport'}
    connected={(33,41),(54,0)} if 'kw_firstmill_trunk.fkp' in plan else {(78,41)}
    for _ in relays:
        connected.update({p for p in relays if any(max(abs(p[i]-q[i]) for i in (0,1))<=50 for q in connected)})
    for name,kind,(x,y),_,attrs,_ in parts:
        if x<85 or (y<30 and not name.startswith('sb_mid')):continue
        if kind in ('storage-chest','requester-chest') or attrs.get('connect_to_logistic_network'):
            if not any(-25<=x-a<25 and -25<=y-b<25 for a,b in connected):
                raise ValueError(('no connected logistics coverage',name,kind,x,y))
    def direction(p,d):
        _,kind,_,rot,_,_=cells[p]
        if kind not in ('transport-belt','underground-belt','splitter') or rot!=d:
            raise ValueError(('belt',p,d,kind,rot))
    for x,source,y,entry,exit_y in [(90,57,60,None,None),(105,45,63,59,61),(114,48,66,59,64)]:
        for k in range(source,y):
            if entry and entry<k<exit_y:continue
            direction((x,k),8)
            if k in (entry,exit_y):
                assert cells[x,k][4]['ug']==('in' if k==entry else 'out')
        for k in range(x,116):direction((k,y),4)
    assert cells[111,60][1]=='splitter' and (111,59) in cells[111,60][-1]
    for y in range(33,60):direction((112,y),0)
    for x in range(112,119):direction((x,32),4)
    for x in range(111,120):direction((x,26),4)
    for y in range(26,32):direction((120,y),8)
    direction((120,32),12)
    direction((119,32),8)
    direction((119,33),8)
    end=BAYS[-1][2]
    for material,y in ROWS.items():
        for x in range(116,end+1):direction((x,y),4)
    # Follow each branch from the lower splitter output to its module port.
    inputs={118:(119,73),132:(132,69),144:(144,68),154:(154,68),
            160:(161,68),158:(165,74),176:(178,69),179:(179,69),193:(193,69),196:(192,98)}
    checked=set()
    for name,lo,hi,taps in BAYS:
        for material,drops in taps.items():
            for x in drops:
                y=ROWS[material]
                splitter=cells[x-1,y]
                if splitter[1]!='splitter' or (x-1,y+1) not in splitter[-1]:raise ValueError(('tap',x,y))
                p=x,y+1
                seen=set()
                while p!=inputs[x]:
                    if p in seen:raise ValueError(('cycle',p))
                    seen.add(p)
                    _,kind,_,rot,attrs,_=cells[p]
                    direction(p,rot)
                    dx,dy={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[rot]
                    if kind=='underground-belt' and attrs['ug']=='in':
                        for n in range(1,6):
                            q=p[0]+n*dx,p[1]+n*dy
                            if q in cells and cells[q][1]=='underground-belt' and cells[q][3]==rot:
                                if cells[q][4]['ug']!='out':raise ValueError(('pair',p,q))
                                p=q
                                break
                        else:raise ValueError(('no exit',p))
                    else:p=p[0]+dx,p[1]+dy
                expected='kw_shopline' if name=='mall' and 'kw_shopline' in names else 'sb_'+name
                if cells[p][0]!=expected:raise ValueError(('input',p))
                checked.add(x)
    if checked!=set(inputs):raise ValueError(checked)
    for x in range(142,end+1):
        if x in (154,189) and 'sb_bank' in names:
            direction((x,53),8)
            continue
        if (x,53) in cells:raise ValueError(('chemical reserve',x,53))
    for x,y,start in [(142,55,80),(174,57,71)]:
        for k in range(x,end+1):direction((k,y),4)
        for k in [*range(y+1,59),61,62,*range(67,start+1)]:direction((x,k),0)
        for k in (67,62,61,58):
            assert cells[x,k][4]['ug']==('in' if k in (67,61) else 'out')
    for x,y,d in [(146,74,4),(146,80,4),(173,71,12)]:
        assert cells[x,y][1:4]==('inserter',(x,y),d)
        if (x,y)==(146,80) and 'kw_stores_boards.fkp' in installed:
            direction((147,80),12)
        else:
            assert cells[x+(1 if d==4 else -1),y][1]=='storage-chest'
    for x in [143,144,145]:direction((x,80),12)
    for x in [143,145]:direction((x,74),12)
    assert cells[145,74][4]['ug']=='in' and cells[143,74][4]['ug']=='out'
    # Follow actual underground pairs through the crossings, including the
    # opposing belts running across the same tiles at different depths.
    def trace(p,end,d):
        dx,dy={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[d]
        for _ in range(300):
            direction(p,d)
            if p==end:return
            n=1
            if cells[p][1]=='underground-belt' and cells[p][4]['ug']=='in':
                for n in range(1,6):
                    q=p[0]+dx*n,p[1]+dy*n
                    if q in cells and cells[q][1]=='underground-belt' and cells[q][3]==d:
                        assert cells[q][4]['ug']=='out', (p,q)
                        break
                else:raise ValueError(('no paired exit',p))
            p=p[0]+dx*n,p[1]+dy*n
        raise ValueError(('unreachable',end))
    pickup='inserter' if 'kw_headwater_coal' in names else 'fast-inserter'
    assert cells[51,26][1:4]==(pickup,(51,26),12)
    trace((52,26),(81,26),4)
    if expansion:
        assert cells[117,25][1]=='splitter'
        trace((118,25),(123,25),4)
        direction((124,25),8)
        trace((124,26),(125,26),4)
        for x in range(133,end+1):direction((x,59),4)
        assert cells[139,60][1]=='splitter'
        for y in range(34,59):direction((133,y),8)
        assert sum(r[0]=='kw_yard_mill' and r[1]=='steel-furnace' for r in parts)==24
    for y in (53,55,57,60,63,66):trace((209 if y==53 else 206,y),(232,y),4)
    for x,y in [(214,55),(218,63),(222,53),(228,57)]:
        assert cells[x-1,y+1][1]=='splitter'
        trace((x,y+1),(x,67),8)
        assert cells[x,68][0]==('kw_bay_science' if 'kw_bay_science' in names else 'sb_science')
    trace((95,100),(93,100),12)
    trace((92,100),(92,101),8)
    trace((92,102),(109,102),4)
    trace((110,102),(110,59),0)
    trace((110,58),(139,58),4)
    trace((140,58),(140,47),0)
    trace((140,46),(200,46),4)
    assert cells[200,47][1]=='splitter'
    trace((201,47),(201,50),8)
    trace((201,51),(208,51),4)
    trace((209,51),(209,52),8)
    direction((210,51),12)
    assert cells[211,51][3]==4
    if 'kw_sour' in names or 'kw_flightpath_sour' in names:
        assert cells[212,51][1:3]==('chemical-plant',(213,50))
        assert cells[212,51][4]['recipe']=='sulfur'
    else:
        assert cells[212,51][1]=='requester-chest'
    assert not any(x>=116 and y>=68 and name in ('kw_petrol_lane','kw_alloy_resin')
                   for name,_,(x,y),*_ in parts), 'blocked south extension'
    if 'kw_alloy_resin' in names:
        trace((201,46),(234,46),4)
        trace((235,46),(235,93),8)
    trace((221,77),(221,100),8)
    trace((221,101),(222,101),4)
    trace((223,101),(223,77),0)
    assert (222,100) not in cells, 'chemical belt can spill into red circuits'
    trace((230,100),(230,72),0)
    assert cells[230,70][1]=='storage-chest'
    if 'sb_moreboards' in names:
        for x in (144,154):trace((x,78),(x,92),8)
        trace((142,94),(142,80),0)
        for y in (88,94):
            trace((145,y),(143,y),12)
            assert cells[146,y][3]==4
            if 'kw_stores_more.fkp' in installed:direction((147,y),12)
            else:assert cells[147,y][1]=='storage-chest'
    if 'sb_bank' in names:
        for x in (154,189):
            trace((x,23),(x,53),8)
            direction((x,54),4)
            assert cells[x+1,54][1]=='splitter' and cells[x+1,55][1]=='splitter'
            for col in (x-11,x+11):trace((col,15),(col,38),8)
            for col in (x-1,x+1):trace((col,19),(col,38),8)
            assert any(max(abs(x-a),abs(13-b))<=55 for a,b in connected)
        trace((190,54),(230,54),4)
        trace((231,54),(231,53),0)
        trace((231,52),(263,52),4)
        print('Two green circuit blocks join y55 and export through (263,52)')
    if 'sb_redworks' in names:
        trace((236,22),(236,93),8)
        trace((237,25),(240,25),4)
        trace((234,45),(237,45),4)
        trace((238,45),(238,32),0)
        trace((239,54),(239,49),0)
        trace((239,48),(238,48),12)
        trace((237,48),(237,31),0)
        trace((245,31),(245,49),8)
        assert cells[238,54][1]=='splitter' and cells[233,45][1]=='splitter'
        assert (251,42) in connected
        assert all(any(max(abs(x-a),abs(y-b))<=55 for a,b in connected)
                   for name,_,(x,y),*_ in parts if name=='sb_redworks')
    if 'sb_launch' in names:
        for y,start in [(50,245),(55,232),(66,232)]:trace((start,y),(263,y),4)
        for x in (235,236):trace((x,47),(x,93),8)
        trace((245,47),(245,49),8)
        for x,y,end_y in [(242,66,93),(249,55,75),(250,50,75)]:
            assert cells[x-1,y+1][1]=='splitter'
            trace((x,y+1),(x,end_y),8)
        assert cells[241,67][4]['output_priority']=='right'
        assert not any(266<=x<=319 and 38<=y<=96 for x,y in cells), 'launch reserve occupied'
        assert not any((x,y) in cells for x in (264,265) for y in (39,42,44,50,55,66))
        trace((243,93),(243,70),0)
        assert cells[243,68][1]=='storage-chest'
        for x in (256,262):assert cells[x,71][1]=='storage-chest'
        assert cells[259,74][1]=='requester-chest'
        print('Launch through x263, bulk drops, red/green circuits and steel OK')
    if 'sb_midhall' in names:
        for x,y in ((253,66),(257,55),(260,50)):
            assert cells[x,y][1]=='splitter' and (x,y-1) in cells[x,y][-1]
        trace((254,65),(254,43),0)
        trace((261,49),(261,43),0)
        trace((258,54),(258,36),0)
        trace((258,35),(264,35),4)
        trace((265,35),(265,180),8)
        trace((265,181),(285,181),4)
        trace((256,42),(256,38),0)
        trace((256,37),(263,37),4)
        trace((264,37),(264,182),8)
        trace((264,183),(277,183),4)
        shops=[a['recipe'] for name,n,_,_,a,_ in parts
               if name.startswith(('sb_mid_', 'kw_flightready_')) and n=='assembling-machine-2']
        # The workshop ribs replace complete recipe groups from the old hall.
        # Check each displaced recipe against the actual installed FK module.
        for group,stem in (('automation','kw_crate_arm'),('fast_inserter','kw_crate_arm'),
                           ('bulk_inserter','kw_armwing_bulk'),('logistics','kw_shopline'),
                           ('logistics_2','kw_speed_red')):
            old='sb_mid_'+group
            if old in names:continue
            assert 'paste '+stem+'.fkp ' in plan, stem
            def products(source):
                return {dict(e.attrs)['recipe'] for e in read_layout(alias(source,installed)+'.fkp').entities.values()
                        if e.name.startswith('assembling-machine')}
            moved=products(old)
            assert moved <= products(stem), (group,stem,moved-products(stem))
            shops.extend(moved)
        assert len(shops)==49 and len(set(shops))==47
        assert {(310,159),(351,159),(310,125),(351,125)}<=connected
        print('Mall power, stock coverage, three bus taps and 47 recipes across shops OK')
    if 'sb_finish' in names:
        assert {(253,136),(276,179)}<=connected
        trace((232,60),(233,60),4)
        trace((234,60),(234,189),8)
        trace((233,63),(233,197),8)
        for x,y,split,last in [(234,190,280,298),(233,198,288,292)]:
            trace((x,y),(split-1,y),4)
            assert cells[split,y][1]=='splitter' and (split,y-1) in cells[split,y][-1]
            trace((split+1,y),(last,y),4)
        for x,y in [(281,189),(283,184),(289,197),(291,192),(293,184),(295,184)]:
            trace((x,y),(x,183),0)
        trace((286,184),(284,184),12)
        direction((296,184),12)
        trace((303,183),(300,183),12)
        trace((303,184),(298,184),12)
        for x,y in [(284,187),(287,187),(292,195),(294,187),(297,187)]:
            for pos in ((x,y+2),(x-1,y-2)):
                assert cells[pos][1]=='fast-inserter' and cells[pos][3]==8, pos
        print('Mall feeds verified from both plate lanes to six inlets')
    print('East extension to x232, six belts, four taps, chemistry and science handoffs OK')
    print('Corridor',116,end,'through rows',len(ROWS),'branch paths',len(checked),'powered loads',len(loads))
    return parts

if __name__=='__main__':
    verify()
    verify(expansion=True)

# Shared stores
