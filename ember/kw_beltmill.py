"""Smelt the surplus ore beside the starter's belt press."""
from pathlib import Path

from fk.api import Catalog, force, read_layout
from spine_build import Parts


def mill():
    p=Parts()
    # Take coal from the existing return. Two ordinary arms take ore off
    # the northbound belt. Sideload the two ingredients from opposite sides.
    p.put('inserter',0,70,'N')
    p.col(0,71,71)
    p.row(0,0,72)
    p.col(1,72,73)
    for y in (76,77):
        p.put('inserter',0,y,'W')
    p.col(1,75,77,'N')
    p.row(1,13,74)
    for x in range(2,13,2):
        p.put('inserter',x,73,'S')
        p.put('stone-furnace',x+1,72)
        # Output crosses the westbound coal lane into the iron belt.
        p.put('long-handed-inserter',x,70,'S')
    for x in (1,5,9,13):p.pole(x,70)
    for x in (3,7,11):p.pole(x,73)
    p.pole(0,75)
    p.save('kw_beltmill')

    # Draw from the belt after both fast arms. Spare plates can now reach the
    # other starter machines even when underground belt stock is full.
    p=Parts()
    p.pole(20,65)
    p.put('inserter',22,65,'E connect_to_logistic_network=true '
          'logistic_condition=\'{"comparator":"<","constant":160,'
          '"first_signal":{"name":"iron-plate","type":"item"}}\'')
    p.put('storage-chest',21,65)
    p.save('kw_surplus')


def independent_inputs():
    # Keep the cross-bench long inserters outside the two ready checks.
    # Otherwise either the chest or long-arm bench can wait on its own output.
    links=Parts()
    for name,dx,dy in [('kw_cases',-4,6),('kw_auto',0,0)]:
        part=Parts()
        for line in Path(name+'.ent').read_text().splitlines():
            if line.startswith('long-handed-inserter '):
                _,pos,d=line.split()
                x,y=map(int,pos.split(','))
                links.put('long-handed-inserter',x+dx,y+dy,d)
            else:part.lines.append(line)
        part.save(name+'_core',f'core = Literal<file="{name}_core.ent"> @({dx},{dy})\n')
    links.save('kw_presslinks')


def check():
    import json
    cat=Catalog.load()
    row=read_layout('kw_beltmill.fkp')
    start=json.loads(Path('sprout90.json').read_text())['entities']
    before={(e['x'],e['y']):e['name'] for e in start}
    poles=[row.xy(e) for e in row.entities.values() if e.name=='small-electric-pole']
    assert before[3,64]=='medium-electric-pole'
    live={(1,70)}
    edges=[(row.xy(row.entities[w.a]),row.xy(row.entities[w.b]))
           for w in row.wires if w.colour=='copper']
    for _ in poles:
        for a,b in edges:
            if a in live or b in live:live.update((a,b))
    assert set(poles)==live
    for e in row.entities.values():
        cells=row.cells(cat,e)
        assert not set(cells)&before.keys(),(row.xy(e),e.name)
        if 'inserter' in e.name:
            x,y=row.xy(e)
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in poles)
            if y==70:
                assert before[x,69]=='transport-belt'
                if x:assert before[x,68]=='transport-belt'
            elif y>=76:assert before[-1,y]=='transport-belt'
    assert before[15,65]=='medium-electric-pole'
    for stem in ('kw_surplus','kw_crossfeed'):
        layout=read_layout(stem+'.fkp')
        for e in layout.entities.values():
            for pos in layout.cells(cat,e):
                assert pos not in before,(pos,before.get(pos))
                before[pos]=e.name
    retrofit=read_layout('kilnway_starter.fkp')
    # The merge tile is iron from both branches. The bin and its arm must
    # stay in the logistics square of the (33,41) starter roboport.
    assert before[33,41]=='roboport'
    assert all(-25<=x-33<25 and -25<=y-41<25 for x,y in [(21,65),(22,65)])
    assert any(retrofit.xy(e)==(23,65) and e.name=='transport-belt'
               and retrofit.dir(e)==4 for e in retrofit.entities.values())
    for e in retrofit.entities.values():
        for pos in retrofit.cells(cat,e):
            assert pos not in {(20,65),(21,65),(22,65)},pos
    def entities(names):
        result=[]
        for name in names:
            l=read_layout(name+'.fkp')
            for e in l.entities.values():
                result.append((e.name,l.xy(e),l.dir(e),e.attrs))
        return sorted(result)
    assert entities(['kw_cases','kw_auto'])==entities(['kw_cases_core','kw_auto_core','kw_presslinks'])
    print('Starter row clear, power coverage checked, bench layout preserved')


if __name__=='__main__':
    force(research='none')
    mill()
    independent_inputs()
    check()
