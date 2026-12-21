"""Prove the chest blank return shares the steel lane without contaminating the port branch."""
from pathlib import Path
import re, sys, json
from fk.api import Catalog, read_reading,read_layout
from kw_westbelts import compile_site
from kw_rim import terrain

def check(build=False):
    c = Catalog.load()
    module = compile_site(c,build,'kw_boxstart_cases')
    press = compile_site(c,build,'kw_portworks')
    original = read_reading('history90_layout.json').layout
    base = {original.xy(e):e for e in original.entities.values()}
    shop = {module.xy(e):e for e in module.entities.values()}
    side = {press.xy(e):e for e in press.entities.values()}
    pads = {q for e in module.entities.values() for q in module.cells(c,e)}
    assert len(pads)==11
    for lay in [original,press]:
        for e in lay.entities.values():
            assert pads.isdisjoint(lay.cells(c,e)),e
    chunks,blocked,_ = terrain()
    for x,y in pads:
        assert (x//32,y//32) in chunks and (x,y) not in blocked
    for stem,i,j,tail in re.findall(r'^  \w+: paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',Path('kilnway.plan').read_text(),re.M):
        if 'on platform' in tail or stem=='kw_boxstart_cases':continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            x,y=l.xy(e)
            if -32<=x+int(i)<=-14 and 44<=y+int(j)<=64:
                assert not any((a+int(i),b+int(j)) in pads for a,b in l.cells(c,e)),(stem,e)
    assert base[-21,57].name=='medium-electric-pole'
    assert (-23,54) in pads
    join = read_layout('forge2steel.fkp')
    source = next(e for e in join.entities.values() if join.xy(e)==(-23,56))
    assert (source.name,join.dir(source))==('transport-belt',4)
    for x in range(-22,-16):
        assert (base[x,56].name,original.dir(base[x,56]))==('transport-belt',4)
    assert original.dir(base[-16,56])==12 and base[-15,56].name=='storage-chest'
    assert dict(shop[-23,53].attrs)['recipe']=='steel-chest'
    assert not module.dir(shop[-22,55])
    for l,hand in ((module,shop[-23,55]),(press,side[-21,55])):
        assert l.dir(hand)==8
        attrs=dict(hand.attrs)
        assert attrs['use_filters']=='true'
        assert json.loads(attrs['filters'])==[dict(index=1,name='steel-plate')]
    settings=json.loads(dict(shop[-23,55].attrs)['logistic_condition'])
    assert settings['first_signal']['name']=='steel-chest'
    assert settings['constant']==3 and settings['comparator']=='<'
    assert 'logistic_condition' not in dict(shop[-22,55].attrs)
    print('Crate line clear. Both steel pickups filtered, steel chests return to (-15,56).')

if __name__=='__main__':check('--build' in sys.argv)
