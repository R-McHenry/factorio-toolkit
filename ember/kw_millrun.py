"""Supply both banks downstream of the western coal taps. Check the two plans."""
from pathlib import Path
import re
from fk.api import read_layout, read_reading, Catalog
from fk.planner import plan
from kw_westbelts import compile_site
from kw_masonry import terrain

# Both (-78,50) and (-60,53) use the same relative module and south outlet.
# The first two taps can empty the mixed belt. Enter downstream of them.
HOPPER = """# Coal for the original 15 furnaces, the 8 steel pairs and the thermal feed.
[
  at 92m10s
  rowFuel: paste kw_westhopper.fkp @18,3 ghosts strict
]
on rowCoal repeat 240s when built rowFuel and free coal >= 160 and (time < 113m or flow iron-plate < 7/s) do carry coal 45 in @-60,53
# Divert a backed-up stack from the last furnace to the bottleneck in the steam shop.
on hotIron repeat 120s when done steamShop and finished @-52,53 >= 75 and have iron-plate < 100 do carry iron-plate 70 out @-52,53
on pipeIron repeat 90s when done steamShop and have iron-plate >= 175 and (ghosts pipe >= 15 or ghosts boiler >= 1 or ghosts steam-engine >= 1) do game --file kw_restock.lua pipe iron-plate 60 -34,-23
on steamEnds repeat 120s when done steamShop and ghosts pipe-to-ground >= 2 and have iron-plate >= 140 do game --file kw_restock.lua pipe-to-ground iron-plate 40 -10,12
"""

GEARS="""  # One live gear press can speed up both AM1s and AM2s as soon as it starts.
  when done machineFeed and finished @-75,40 >= 1 and have fast-inserter >= 1
  upgrade @-77,40 inserter fast-inserter
]
[
  when built machineFeed and have fast-inserter >= 5"""

def integrated(text):
    if 'rowFuel: paste' in text:
        return text
    def swap(a,b):
        nonlocal text
        assert text.count(a)==1,a
        text=text.replace(a,b)
    swap('  when built machineFeed and have fast-inserter >= 6\n  upgrade @-77,40 inserter fast-inserter',GEARS)
    swap('  at 105m\n  # Six drills serve','  at 102m\n  # Six drills serve')
    if 'plantWorks: paste' in text:
        swap('  at 139m50s\n  read -255,-245,563,249','  at 139m50s\n  read -255,-245,563,249\n  at 149m50s\n  read -255,-245,563,249\n  at 159m50s\n  read -255,-245,563,249')
    pos=text.rindex('\n)\nend ')
    return text[:pos]+'\n'+HOPPER+text[pos:]

def check():
    cat=Catalog.load()
    stamp=compile_site(cat,False,'kw_westhopper')
    feed={(x+18,y+3):(e.name,stamp.dir(e)or 0) for e in stamp.entities.values() for x,y in [stamp.xy(e)]}
    assert feed=={(-60,53):('iron-chest',0),(-60,54):('inserter',0)}
    assert not feed.keys() & terrain()[1]
    for f in ('kilnway.plan','kilnway-open.plan'):
        s=integrated(Path(f).read_text())
        assert HOPPER in s and GEARS in s and s==integrated(s)
        p=plan.parse(s)
        plan.check(p)
        plan.check_names(p)
        board={}
        for label,stem,a,b,tail in [('base','',0,0,'')]+re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',s,re.M):
            if label=='rowFuel' or 'on platform' in tail:continue
            l=read_layout(stem+'.fkp') if stem else read_reading('history90_layout.json').layout
            for e in l.entities.values():
                x,y=l.xy(e)
                if not(-86<=x+int(a)<=-28 and 33<=y+int(b)<=64):continue
                for i,j in l.cells(cat,e):
                    board[i+int(a),j+int(b)]=e.name,l.dir(e) or 0
        assert not feed.keys() & board.keys()
        assert board[-60,56][0]=='small-electric-pole'
        assert all(board[x,55]==('transport-belt',4) for x in range(-61,-30))
        assert all(board[-62,y]==('inserter',4) for y in (56,57))
        assert board[-77,40]==('inserter',12)
        assert board[-78,40]==('transport-belt',0)
        assert board[-75,40][0].startswith('assembling-machine')
        print(f,'two separate coal injections, 31 clear belt tiles, western gear intake verified')

if __name__=='__main__':check()
