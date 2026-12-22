"""Survey a campaign at a recorded tick in a separate paused private FK game.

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


def checkpoint(stem,name=None,minute=None):
    from fk.planner import checkpoints as cp, plan as parser
    archived=record(stem,'.plan')
    source=archived if archived.exists() else Path('preview_'+stem+'.plan')
    plan=parser.parse(source.read_text(encoding='utf8'))
    folder=archived.parents[1]
    tick=plan.end[1] if minute is None else minute*3600
    assert tick<=plan.end[1] and tick in read(stem)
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
    raise ValueError('No exact checkpoint at the requested tick for '+stem)


def suffix(minute):
    return '.final.json' if minute is None else f'.at-{minute}.json'


def capture(stem,name=None,minute=None):
    from fk.game.server import Server
    from fk.game.game import Game
    from fk.game.read import read as read_area
    from fk.game.reading import dump
    dest=record(stem,suffix(minute))
    if dest.exists():raise FileExistsError(dest)
    save,tick=checkpoint(stem,name,minute)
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
        # Observe attack positions without touching the running planner.
        enemies=json.loads(game.lua("""
          local out={}
          for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{
            area={{-320,-340},{615,275}},force='enemy',type={'unit','unit-spawner','turret'}}) do
            local p=e.position
            out[#out+1]={math.floor(p.x), math.floor(p.y), e.name}
          end
          rcon.print(helpers.table_to_json(out))""")) or []
        assert isinstance(enemies,list)
        assert game.tick()==result.tick==tick
    finally:
        server.stop()
    totals=Counter(s.state for s in result.seen.values())
    last=read(stem)[tick]
    assert totals['ghost']==sum(last['ghosts'].values()),(totals,last['ghosts'])
    print('Nauvis',totals,'box',result.area)
    tmp=dest.with_suffix('.partial')
    dump(result,str(tmp))
    print(len(enemies),'enemies in perimeter survey box')
    dest.with_suffix('.enemies.json').write_text(json.dumps(enemies))
    tmp.replace(dest)


def final_view(stem,minute=None):
    """Return a map row compatible with the recorded in-plan area reads."""
    path=record(stem,suffix(minute))
    if not path.exists():return None
    data=json.loads(path.read_bytes())
    assert data['surface']=='nauvis'
    words='read '+','.join(map(str,data['area']))
    layer={e['key']:e for e in data['entities']}
    assert layer.keys()==data['seen'].keys()
    enemy_file=path.with_suffix('.enemies.json')
    enemies=json.loads(enemy_file.read_bytes()) if enemy_file.exists() else []
    return dict(row='view',words=words,tick=data['tick'],endSurvey=True,enemies=enemies,
                result=dict(layout={'entities':layer},seen=data['seen']))


# Longer observations can share an exact earlier survey. Compare every
# recorded minute before displaying any of the earlier map's buildings.
PREFIX_SURVEYS={'kw_westscience300':'kw_westscience240'}


def events(stem,markers,through=None):
    """Include paused views only at their original ticks, in time order."""
    last=None
    prefix=PREFIX_SURVEYS.get(stem)
    prior={}
    if prefix and record(prefix,'.final.json').exists():
        prior=read(prefix)
        if through is not None and through<max(prior):prior.clear()
        elif prior:
            shared=read(stem)
            assert all(shared.get(t)==r for t,r in prior.items()),'Survey prefix mismatch in '+stem
    from collections import deque
    saved={}
    if prior:saved[max(prior)]=(prefix,None)
    # Reuse only surveys on the common prefix of the three supply runs.
    matched={'kw_copperlink300':240,'kw_orebridge300':230}
    if stem in matched:
        base='kw_reach300'
        end=matched[stem]*3600
        if through is not None:end=min(through,end)
        ref=read(base)
        shared=read(stem)
        assert all(shared.get(t)==v for t,v in ref.items() if t<=end)
        for m in (180,210,240):
            if m*3600<=end and record(base,suffix(m)).exists():
                saved[m*3600]=(base,m)
    for path in record(stem,'.jsonl').parent.glob(stem+'.at-*.json'):
        match=re.fullmatch(re.escape(stem)+r'\.at-(\d+)\.json',path.name)
        if not match:continue
        m=int(match[1])
        if through is None or m*3600<=through:saved[m*3600]=(stem,m)
    pending=deque(sorted(saved))
    def paused(t):
        frame=final_view(*saved[t])
        assert frame['tick']==t
        return frame
    with record(stem,'.jsonl').open('rb') as src:
        for raw in src:
            if not any(k in raw for k in markers) and b'"interval"' not in raw:continue
            event=json.loads(raw)
            if event.get('row')=='interval':last=event['tick']
            # FK writes the reused interval rows before the reused views.
            # Only a later view should supersede the paused observation.
            if event.get('row')=='view':
                while pending and pending[0]<event['tick']:
                    yield paused(pending.popleft())
            yield event
    for tick in pending:
        if last and tick<=last:yield paused(tick)
    if not last or (through is not None and last>through):return
    survey=final_view(stem)
    if survey is not None:
        assert survey['tick']==last
        yield survey


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run')
    ap.add_argument('--save')
    ap.add_argument('--minute',type=int,help='Exact intermediate checkpoint minute')
    args=ap.parse_args()
    capture(args.run,args.save,args.minute)
