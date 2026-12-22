"""Route smelted copper and the balanced iron lane to the two northern board banks and the eastern cable makers.

Build the long branches before replacing either straight belt with its splitter.
The upstream factories keep their existing path while a branch fills in.
"""
from collections import Counter
from pathlib import Path
import re
import sys
from fk.api import Catalog, force, read_layout
from spine_build import Parts

# Source tiles being converted to tees. Their ordinary outputs continue straight.
TAPS = {(105,49):'sb_head', (143,59):'kw_yard_mill'}
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}


def build():
    p=Parts()
    def tunnel(x,y,d,length=5):
        assert 2<=length<=5
        i,j=STEP['NESW'.index(d)*4]
        p.put('underground-belt',x,y,d+' ug=in')
        p.put('underground-belt',x+i*length,y+j*length,d+' ug=out')

    # Copper goes east below the smelters, then north between steel and iron II.
    p.row(106,110,50)
    tunnel(111,50,'E')
    p.row(117,121,50)
    for y in (50,44,38,32,26,20,14):
        tunnel(122,y,'N')
    p.row(122,130,8)
    tunnel(131,8,'E')
    p.row(137,152,8)
    # Left tap goes straight through to the east bank. The second output
    # descends under the iron header before reaching the west bank.
    p.put('splitter',153,9,'E')
    for x in (154,189):
        tunnel(x,9,'S',3)
    p.row(154,186,8)
    # Keep the southbound bank feed, send its surplus to all five cable
    # presses. Cross above the acid, battery and sulfur lines and pass
    # under the alloy works at (224,7).
    p.put('splitter',187,8,'E')
    p.row(188,188,8)
    p.col(189,8,8)
    p.row(188,189,7)
    for x in range(190,232,6):tunnel(x,7,'E')
    p.row(232,235,7)
    p.col(236,7,7)
    for y in (8,14):tunnel(236,y,'S')
    p.col(236,20,21)

    # Take from the belt past the x139 balancer. Clear the green return and
    # the plastic cross-feed, then run parallel to the copper branch.
    p.col(144,58,58,'N')
    tunnel(144,57,'N')
    p.row(142,144,51,'W')
    p.col(141,49,51,'N')
    for y in (48,42,36,30,24,18):
        tunnel(141,y,'N')
    p.col(141,12,12,'N')
    p.row(141,151,11)
    p.put('splitter',152,12,'E')
    p.col(153,12,12)
    p.row(153,187,11)
    p.col(188,11,12)
    p.save('kw_bankfeed','''module BankFeed box (106,7) (236,58) {
  belts = Literal<file="kw_bankfeed.ent"> @(0,0)
  port copper: in copper-plate @cells (106,50)
  port iron: in iron-plate @(144,58,s)
  port westCu: out copper-plate @cells (154,12)
  port westFe: out iron-plate @cells (153,12)
  port eastCu: out copper-plate @cells (189,12)
  port cableCu: out copper-plate @cells (236,21)
  port eastFe: out iron-plate @cells (188,12)
  net copperFeed: copper -> westCu, eastCu, cableCu
  net ironFeed: iron -> westFe, eastFe
}
lines = BankFeed @(0,0)
''')
    p=Parts()
    p.put('splitter',105,49,'S')
    p.put('splitter',143,59,'E')
    p.save('kw_banktaps')


def check():
    cat=Catalog.load()
    occupied={}
    planned=Path('kilnway.plan').read_text()
    own=('kw_bankfeed','kw_banktaps')
    pastes=set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',planned))
    pastes.update((stem,'0','0') for stem in ('kw_yard_mill','kw_ore2'))
    for stem,a,b in sorted(pastes):
        if stem in own:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                occupied[i+int(a),j+int(b)] = (stem,e.name,l.dir(e) or 0)
    cells={}
    for stem in own:
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for q in l.cells(cat,e):
                assert q not in cells,(q,stem)
                if q in TAPS:
                    assert occupied[q]==(TAPS[q],'transport-belt',l.dir(e)),(q,occupied[q])
                else:
                    assert q not in occupied,(q,occupied.get(q),e.name)
                cells[q]=e.name,l.dir(e) or 0,dict(e.attrs).get('ug')

    reached=set()
    def walk(q,goal,east,cable=False):
        path=set()
        while q!=goal:
            assert q in cells and q not in path,(q,goal)
            path.add(q)
            n,d,u=cells[q]
            if n=='splitter':
                if q==(105,49): q=(106,50)
                elif q==(143,59): q=(144,58)
                elif q==(187,8):q=(188,7 if cable else 8)
                else:q=(q[0]+1,q[1]+int(not east))
                continue
            dx,dy=STEP[d]
            if u=='in':
                for k in range(1,6):
                    out=q[0]+k*dx,q[1]+k*dy
                    if cells.get(out)==(n,d,'out'):
                        q=out
                        break
                else:raise ValueError(('unpaired',q))
            else:q=q[0]+dx,q[1]+dy
        reached.update(path)
        assert occupied[q][2]==8
        assert occupied[q][0]==('sb_redworks' if cable else 'sb_bank2' if east else 'sb_bank')
    for east in (False,True):
        walk((105,49),(154+35*east,13),east)
        walk((143,59),(153+35*east,13),east)
    walk((105,49),(236,22),True,True)
    assert all(k in reached or v[0]=='splitter' for k,v in cells.items())
    assert occupied[105,50]==('sb_head','transport-belt',8)
    assert occupied[144,59]==('kw_yard_mill','transport-belt',4)
    print('Both metals reach both board banks. Cable copper reaches red works. Both through lanes remain open.')
    print(Counter(v[0] for v in cells.values()))


if __name__=='__main__':
    force(research='none')
    if '--check' not in sys.argv:build()
    check()
