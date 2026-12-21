"""One paired science rib and 26 laboratories with a single reclaimed requester.

From ember with PYTHONPATH=C:/fk run python -B kw_supplement.py --build
and python -B kw_supplement_check.py for supplied rates and site checks.
"""
from pathlib import Path
import sys

from spine_build import Parts


def feed():
    p=Parts()
    # Drain both ends of the board bay without replacing any working belt.
    p.row(144,145,93)
    p.put('underground-belt',146,93,'E ug=in')
    p.put('underground-belt',151,93,'E ug=out')
    p.col(152,93,97)
    p.under(152,98,103)
    p.col(152,104,105)
    p.col(154,93,105)
    for x in (152,154):
        p.under(x,106,110)
        p.col(x,111,117)
    p.save('kw_supplement_feed')
    p=Parts()
    for y in (110,116,122,128,132):
        p.pole(125,y)
    p.put('roboport',128,134)
    p.save('kw_supplement_port')


def paired():
    p=Parts()
    lines=['import Assembler from "machines.fk"',
        'module PairedScience box (0,0) (49,29) {',
        '  runs = Literal<file="kw_supplement_pair.ent"> @(0,0)',
        '  port iron: in iron-plate @(47,0,n)',
        '  port copper: in copper-plate @(49,0,n)',
        '  port logistic, automatic: out logistic-science-pack | automation-science-pack @(21,29,s)']
    def bench(k,recipe,x,y):
        lines.append(f'  {k} = Assembler<entity=assembling-machine-2,recipe={recipe}> @({x-105},{y-118})')
    def fast(x,y,d='N'):
        p.put('fast-inserter',x,y,d)
    # Two iron branches for parallel gear presses, the belt and inserter
    # recipes, and the local electronic-circuit assembler.
    p.col(152,118,120)
    p.put('splitter',151,121,'S')
    p.col(151,122,123)
    p.row(150,151,124,'W')
    p.put('splitter',149,124,'W')
    p.row(135,148,124,'W')
    p.col(148,125,128)
    p.under(148,129,133)
    p.col(148,134,136)
    p.row(148,148,137,'W')
    p.col(147,137,137,'N')
    p.row(152,153,122)
    p.col(154,122,139)
    p.col(154,118,118)
    p.row(154,154,119,'W')
    p.col(153,119,119)
    p.under(153,120,124)
    p.col(153,125,131)
    p.row(136,153,132,'W')
    p.put('underground-belt',135,132,'W ug=in')
    p.put('underground-belt',133,132,'W ug=out')
    p.row(131,132,132,'W')
    p.col(130,132,132,'N')
    for i,x in enumerate((136,142)):
        bench('gear'+str(i),'iron-gear-wheel',x,127)
        fast(x-1,125)
        fast(x+1,125)
        fast(x,129)
        p.pole(x,125)
        p.pole(x+1,129)
    p.row(136,142,130,'W')
    p.put('splitter',135,130,'W')
    p.row(131,134,130,'W')
    p.col(130,130,130)
    p.col(134,131,133)
    p.row(134,146,134)
    p.col(147,134,135)
    p.row(140,147,136,'W')
    # Copper cable and boards transfer directly. Two hands carry 180 wire/min.
    bench('cable','copper-cable',151,135)
    bench('board','electronic-circuit',151,139)
    fast(151,133)
    fast(150,137)
    fast(152,137)
    fast(153,139,'E')
    bench('arm','inserter',147,139)
    fast(149,139,'E')
    fast(146,137)
    fast(147,141)
    bench('belt','transport-belt',141,139)
    fast(141,137)
    fast(141,141)
    for x,y in [(147,129),(150,133),(151,137),(145,137),(146,141),(140,137),(140,141)]:
        p.pole(x,y)
    # Feed each long row from a single, deliberately two-sided merge.
    p.col(147,142,143)
    p.row(136,147,144,'W')
    p.col(135,144,144,'N')
    p.row(136,141,142,'W')
    p.col(135,142,142)
    p.row(106,135,143,'W')
    p.row(106,130,131,'W')
    p.row(106,132,137)
    for tag,count,recipe,y,d,sign in [('red',7,'automation-science-pack',134,'N',1),
                                      ('green',8,'logistic-science-pack',140,'S',-1)]:
        for i in range(count):
            x=106+3*i
            bench(tag+str(i),recipe,x,y)
            for r in (-2,2):
                p.put('inserter',x,y+r,d)
                p.pole(x-1,y+r)
    p.col(133,137,140)
    p.under(133,141,145)
    p.row(127,133,146,'W')
    p.col(126,146,147)
    red=', '.join(f'red{i}.feed' for i in range(7))
    green=', '.join(f'green{i}.feed' for i in range(8))
    p.pole(131,125)
    p.pole(123,147)
    lines += ['  net metal: iron -> gear0.feed, gear1.feed, board.feed, belt.feed, arm.feed',
              f'  net stock: copper -> cable.feed, {red}',
              f'  net gears: gear0.take, gear1.take -> belt.feed, arm.feed, {red}',
              '  net winding: cable.take -> board.feed',
              '  net chips: board.take -> arm.feed',
              f'  net belts: belt.take -> {green}',
              f'  net arms: arm.take -> {green}',
              '  net resultRed: '+', '.join(f'red{i}.take' for i in range(7))+' -> automatic',
              '  net resultGreen: '+', '.join(f'green{i}.take' for i in range(8))+' -> logistic',
              '}', 'rib = PairedScience @(105,118)']
    q=Parts()
    for line in p.lines:
        name,pt,*attrs=line.split()
        x,y=map(int,pt.split(','))
        q.put(name,x-105,y-118,' '.join(attrs))
    q.save('kw_supplement_pair','\n'.join(lines)+'\n')


def faculty():
    p=Parts()
    # Share one existing logistics chest among two chains of six and two of seven labs.
    # Every lab has its own arm drawing red and green packs from belts.
    for a,b,d in [(1,0,'W'),(-1,0,'E'),(0,1,'N'),(0,-1,'S')]:
        p.put('fast-inserter',a,b,d)
    for i in range(7):
        for s in (-1,1):
            for x,y in ([(3+4*i,0),(4*i,-3)] if i<6 else [(4*i,-3)]):
                p.put('lab',s*x,s*y)
                if i:
                    p.put('fast-inserter',s*(x-2),s*y,'W' if s==1 else 'E')
                ay=s*(2 if y==0 else -5)
                p.put('inserter',s*x,ay,'S' if ay>0 else 'N')
                p.pole(s*(x+1),ay)
    for s in (1,-1):
        p.pole(2*s,2*s)
    # Two copies of the same half loop, split equally at the pack outlet.
    p.put('splitter',-3,-7,'S')
    p.col(-3,-6,-4)
    p.row(-25,-3,-3,'W')
    p.col(-26,-3,5)
    p.row(-26,0,6)
    p.row(-2,25,-6)
    p.col(26,-6,2)
    p.row(3,26,3,'W')
    p.save('kw_supplement_faculty','''module Faculty box (-26,-7) (26,6) {
  bank = Literal<file="kw_supplement_faculty.ent"> @(0,0)
  port green, red: in logistic-science-pack | automation-science-pack @(-2,-7,n)
}
south = Faculty @(128,155)
''')
    p=Parts()
    p.put('requester-chest',128,155)
    p.save('kw_supplement_desk')


if __name__=='__main__' and '--build' in sys.argv:
    feed()
    paired()
    faculty()
