"""Compile the eastbound metal corridor. Run from C:/fk/ember with PYTHONPATH=C:/fk."""
from pathlib import Path
from make_kilnway import build
from fk.api import Catalog, read_layout
import re

# Each bay owns a continuous slice and its taps. Append bays on the east.
ROWS = dict(iron=60, copper=63, steel=66)
# Tap x is the drop column. The splitter stands one column to its west.
BAYS = [
    ('mall',116,142,dict(iron=[132],copper=[118])),
    ('boards',143,156,dict(iron=[144],copper=[154])),
    ('engines',157,173,dict(iron=[160],steel=[158])),
    ('oil',174,198,dict(iron=[179,193],copper=[176],steel=[196])),
    ('extension',199,206,{})
]

class Parts:
    def __init__(self):
        self.lines=[]
    def put(self,name,x,y,d=''):
        self.lines.append(f'{name} {x},{y} {d}'.strip())
    def row(self,x1,x2,y,d='E'):
        for x in range(x1,x2+1): self.put('transport-belt',x,y,d)
    def col(self,x,y1,y2,d='S'):
        for y in range(y1,y2+1): self.put('transport-belt',x,y,d)
    def pole(self,x,y):
        self.put('small-electric-pole',x,y)
    def under(self,x,y1,y2):
        if not 2<=y2-y1<=5: raise ValueError((x,y1,y2))
        self.put('underground-belt',x,y1,'S ug=in')
        self.put('underground-belt',x,y2,'S ug=out')
    def save(self,name,source=None):
        Path(name+'.ent').write_text('\n'.join(self.lines)+'\n',encoding='utf8')
        if not source: source=f'parts = Literal<file="{name}.ent"> @(0,0)\n'
        Path(name+'.fk').write_text(source,encoding='utf8')
        build(name)

def fuel():
    p=Parts()
    p.put('fast-inserter',51,26,'W')
    p.row(52,81,26)
    for x,y in [(48,39),(48,33),(52,28)]:p.pole(x,y)
    p.save('sb_coal')

def smelters():
    p=Parts()
    p.col(90,58,59)
    p.row(90,110,60)
    p.put('splitter',111,60,'E')
    p.row(112,115,60)
    p.col(105,46,58)
    p.under(105,59,61)
    p.col(105,62,62)
    p.row(105,115,63)
    p.col(112,33,59,'N')
    p.row(112,118,32)
    p.col(119,32,32)
    p.row(112,116,26)
    p.put('splitter',117,26,'E')
    p.row(118,119,26)
    p.col(120,26,31)
    p.row(120,120,32,'W')
    for y in range(34,49,2):
        for x in (115,118):p.pole(x,y)
    p.col(114,49,58)
    p.under(114,59,64)
    p.col(114,65,65)
    p.row(114,115,66)
    for y in [27,33,39,45,51,57]:p.pole(123,y)
    p.pole(118,53)
    p.pole(119,57)
    p.save('sb_head','''import SmeltCell from "rows.fk"
row = Stack<cell=SmeltCell,entity=steel-furnace,recipe=steel-plate,ore=iron-plate,fuel=coal,out=steel-plate,n=8,along=p_out> @(116,34,rot 1)
feed = Literal<file="sb_head.ent"> @(0,0)
''')

def corridor():
    for name,lo,hi,taps in BAYS:
        p=Parts()
        for metal,y in ROWS.items():
            drops=taps.get(metal,[])
            for x in range(lo,hi+1):
                if x==139 and y==60:p.put('splitter',139,60,'E')
                elif x+1 in drops:p.put('splitter',x,y+1,'E')
                else:p.row(x,x,y)
            for x in drops:
                p.col(x,y+1,y+1)
                if y<66:p.under(x,y+2,67)
        if name=='mall':
            p.col(118,68,72)
            p.row(118,118,73)
            p.col(132,68,68)
        if name=='engines':
            p.row(160,160,68)
            p.col(158,68,73)
            p.row(158,164,74)
        if name=='oil':
            p.row(176,177,68)
            p.col(178,68,68)
            p.col(179,68,68)
            p.col(193,68,68)
            p.col(196,68,99)
            p.row(193,196,100,'W')
            p.col(192,99,100,'N')
        p.save('sb_'+name+'_bus')

def grid():
    p=Parts()
    for x in [122,128,134,140,146,152,156,162,169,175,181,187,191]:
        p.pole(x,67)
    p.pole(122,62)
    for x,y in [(127,85),(131,85),(127,91),(132,95),(137,98),(143,99),
                (175,73),(175,79),(175,85),(175,91),(175,97),(175,103)]:
        p.pole(x,y)
    for y in range(109,130,6):p.pole(175,y)
    p.pole(171,130)
    for y in range(134,225,6):p.pole(171,y)
    p.pole(171,229)
    p.save('sb_grid')

def exports():
    for name,x,y,start in [('green',142,55,80),('motor',174,57,71)]:
        p=Parts()
        if name=='green':
            for k in [74,80]:p.put('inserter',146,k,'E')
            p.row(143,145,80,'W')
            p.put('underground-belt',145,74,'W ug=in')
            p.put('underground-belt',143,74,'W ug=out')
        else:p.put('inserter',173,71,'W')
        p.col(x,68,start,'N')
        for a,b in [(67,62),(61,58)]:
            p.put('underground-belt',x,a,'N ug=in')
            p.put('underground-belt',x,b,'N ug=out')
        p.col(x,y+1,57,'N')
        if name=='green':
            for col in range(x,BAYS[-1][2]+1):
                p.put('splitter' if col in (155,190) else 'transport-belt',col,y,'E')
        else:p.row(x,BAYS[-1][2],y)
        p.save('sb_'+name+'_return')

def second_mill():
    # Dedicated ore inlet. Coal comes from the top splitter output in sb_head.
    p=Parts()
    p.row(118,123,25)
    p.col(124,25,25)
    p.row(124,124,26)
    p.col(133,26,30)
    p.put('splitter',133,31,'S')
    p.row(129,133,32,'W')
    p.row(134,137,32)
    for x in [128,138]:p.col(x,32,33)
    p.put('splitter',125,27,'E')
    p.row(126,126,27)
    p.col(127,27,31)
    p.row(127,127,32)
    p.row(126,131,26)
    p.put('underground-belt',132,26,'E ug=in')
    p.put('underground-belt',134,26,'E ug=out')
    p.row(135,138,26)
    p.col(139,26,31)
    p.row(139,139,32,'W')
    for x in (129,132,134,137):
        for y in [34,38,42,46,50,54,56]:p.pole(x,y)
    p.col(133,58,58)
    p.row(133,138,59)
    p.row(140,BAYS[-1][2],59)
    p.save('sb_second','''import Twin from "kilnway_cells.fk"
iron = Stack<cell=Twin,ore=iron-ore,recipe=iron-plate,product=iron-plate,n=12,along=plates> @(133,34)
feed = Literal<file="sb_second.ent"> @(0,0)
''')

def district():
    fuel()
    smelters()
    corridor()
    grid()
    exports()
    second_mill()
    for n in ('sb_mall','sb_boards','sb_engines','sb_oil','sb_ironbin','sb_reserve'):
        build(n)

if __name__=='__main__':
    district()
