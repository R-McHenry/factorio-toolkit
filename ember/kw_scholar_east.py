"""Add a second pipe source and five motors to the east engine workshop."""
from pathlib import Path
from spine_build import Parts


def build_east():
    p=Parts()
    # Feed a new pipe maker from the same local iron branch. The long arm
    # crosses the steel lane to the pipe side of the mixed feed.
    p.put('fast-inserter',160,69,'N')
    p.col(160,70,70)
    p.under(160,71,76)
    p.row(160,162,77)
    p.put('fast-inserter',162,78,'N')
    p.put('assembling-machine-2',162,80,'recipe=pipe')
    p.put('long-handed-inserter',164,80,'W')
    p.pole(164,78)
    # Clear both fuel lines. The new machines mirror the old ones and share
    # their steel lane, combined pipe/gear lane and northbound output.
    p.col(165,103,103)
    for x in (165,166):
        p.under(x,104,108)
        p.col(x,109,120 if x==165 else 121)
    p.put('underground-belt',172,108,'N ug=in')
    p.put('underground-belt',172,104,'N ug=out')
    p.col(172,109,121,'N')
    for y in range(109,122,3):
        p.put('assembling-machine-2',169,y,'recipe=engine-unit')
        p.put('inserter',167,y,'W')
        p.put('long-handed-inserter',167,y-1,'W')
        p.put('inserter',171,y,'W')
        for x in (167,171):
            p.pole(x,y+1)
    p.save('kw_scholar_east', Path('kw_scholar_east.fk').read_text(encoding='utf8'))


if __name__=='__main__':
    build_east()
