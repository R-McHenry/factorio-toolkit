"""Survey a completed campaign at its exact last tick in a separate private FK game.

The plan remains the source of all orders. A capture neither runs more ticks
nor appends to the archived campaign. Check the full matching checkpoint key
before opening its world. Pass a record name and optionally --save play-....
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from kw_window import read, record


def checkpoint(stem,name=None):
    from fk.planner import checkpoints as cp, plan as parser
    archived=record(stem,'.plan')
    plan=parser.parse(archived.read_text(encoding='utf8'))
    folder=archived.parents[1]
    tick=max(read(stem))
    assert plan.end[1]==tick
    directory=folder/'checkpoints'
    if name:
        if not re.fullmatch('play-[a-f0-9]{12}',name):raise ValueError(name)
        files=[directory/(name+'.json')]
    else:
        files=sorted(directory.glob('play-*.json'),key=lambda f:f.stat().st_mtime,reverse=True)
    # The embedded record can be hundreds of MB. Only the snapshot is needed.
    for path in files:
        with path.open('rb') as f:
            head=f.read(256)
            match=re.search(rb'"tick": (\d+), "start": (\d+)',head)
            if not match or int(match[1])!=tick or int(match[2])!=90*3600:continue
            while b', "record": [' not in head:
                part=f.read(256*1024)
                if not part:raise ValueError('Missing checkpoint snapshot')
                head+=part
        meta=json.loads(head.partition(b', "record": [')[0]+b'}')
        states=[(tuple(e['place']),e['started'] is not None,e['done'] is not None) for e in meta['snapshot']]
        if cp._key(plan,states,'.')!=meta['key']:continue
        assert meta['save']==path.stem=='play-'+meta['key'][:12]
        return folder/'planner/write/saves'/(path.stem+'.zip'),tick
    raise ValueError('No exact final checkpoint for '+stem)


def capture(stem,name=None):
    from fk.game.server import Server
    from fk.game.game import Game
    from fk.game.read import read as read_area
    from fk.game.reading import dump
    dest=record(stem,'.final.json')
    if dest.exists():raise FileExistsError(dest)
    save,tick=checkpoint(stem,name)
    print(stem,'verified',save.stem,'at',tick,flush=True)
    root=dest.parents[2]/('survey-'+stem)
    server=Server(str(root),name='Ember final survey',own_mods=str(dest.parents[1]/'mods'))
    try:
        channel=server.start(save=str(save.resolve()),rcon_timeout=150,
                             probe='game.tick_paused = true rcon.print(game.tick)')
        game=Game(channel,str(root),kind='planner')
        game.script_output=server.script_output
        assert game.tick()==tick
        result=read_area(game)
        assert game.tick()==result.tick==tick
    finally:
        server.stop()
    totals=Counter(s.state for s in result.seen.values())
    last=read(stem)[tick]
    assert totals['ghost']==sum(last['ghosts'].values()),(totals,last['ghosts'])
    print('Nauvis',totals,'box',result.area)
    tmp=dest.with_suffix('.partial')
    dump(result,str(tmp))
    tmp.replace(dest)


def final_view(stem):
    """Return a map row compatible with the recorded in-plan area reads."""
    path=record(stem,'.final.json')
    if not path.exists():return None
    data=json.loads(path.read_bytes())
    assert data['surface']=='nauvis'
    words='read '+','.join(map(str,data['area']))
    layer={e['key']:e for e in data['entities']}
    assert layer.keys()==data['seen'].keys()
    return dict(row='view',words=words,tick=data['tick'],endSurvey=True,
                result=dict(layout={'entities':layer},seen=data['seen']))


def events(stem,markers,through=None):
    """Append the separately captured paused view only at the matching tick."""
    last=None
    with record(stem,'.jsonl').open('rb') as src:
        for raw in src:
            if not any(k in raw for k in markers) and b'"interval"' not in raw:continue
            event=json.loads(raw)
            if event.get('row')=='interval':last=event['tick']
            yield event
    if not last or (through is not None and last>through):return
    survey=final_view(stem)
    if survey is not None:
        assert survey['tick']==last
        yield survey


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run')
    ap.add_argument('--save')
    args=ap.parse_args()
    capture(args.run,args.save)
