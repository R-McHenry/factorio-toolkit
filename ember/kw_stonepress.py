"""Take stone directly off the quarry's mixed belt. Robots collect the furnaces."""
from pathlib import Path
import re,sys
from fk.api import Catalog,read_layout,read_reading
from kw_masonry import terrain
from spine_build import Parts

NAME='kw_stonepress'
ORDERS="""[
  when done nearStone
  stonePress: paste kw_stonepress.fkp @0,0 ghosts strict
  wire @69,4 small-electric-pole @71,2 small-electric-pole copper
]
# The quarry bin is four tiles from the press. Keep feeding the press
# whenever stone backs up there before the southern belt closes.
on quarryStock repeat 45s when built stonePress and time < 123m and have stone >= 40 and ghosts stone-furnace >= 8 do carry stone 40 in @70,0
on ovenPickup repeat 15s when done stonePress and finished @70,0 >= 1 and ghosts stone-furnace >= 1 and free stone-furnace < 8 do carry stone-furnace 4 out @70,0"""

def build():
    p=Parts()
    p.put('assembling-machine-1',70,0,'recipe=stone-furnace')
    p.put('inserter',70,2,'S')
    p.pole(71,2)
    p.save(NAME)

def check():
    cat=Catalog.load()
    text=Path('kilnway.plan').read_text()
    assert ORDERS in text
    other={}
    for name,dx,dy,tail in [('base',0,0,'')]+re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if name==NAME or 'on platform' in tail:continue
        l=read_reading('history90_layout.json').layout if name=='base' else read_layout(name+'.fkp')
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                if 64<=x+int(dx)<=75 and -4<=y+int(dy)<=6:
                    other[x+int(dx),y+int(dy)]=(e.name,l.dir(e) or 0)
    _,blocked,_,chunks=terrain()
    press=read_layout(NAME+'.fkp')
    cells={}
    for e in press.entities.values():
        for q in press.cells(cat,e):
            x,y=q
            assert q not in blocked and (x//32,y//32) in chunks
            assert q not in other and q not in cells,(q,other.get(q))
            assert max(abs(x-54),abs(y))<25
            cells[q]=e.name,press.dir(e) or 0
    assert cells[70,1][0]=='assembling-machine-1'
    assert cells[70,2]==('inserter',8)
    assert cells[71,2][0]==other[69,4][0]=='small-electric-pole'
    assert other[70,3]==('transport-belt',4)
    assert [(a['name'],a['amount']) for a in cat.recipe('stone-furnace')['ingredients']]==[('stone',5)]
    print('Quarry press clear. Mixed belt at 70,3 feeds the arm at 70,2. Network pickup at 70,0.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()
