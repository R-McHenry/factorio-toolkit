"""Local Kilnway playback. Limit FK's prefix search to recent planner metadata.
The original plan and its files are still hashed by FK, and --fresh still works.
The wrapper neither selects a named game save nor changes the simulation clock.
"""
from pathlib import Path
import importlib,json,os,re,sys
from unittest.mock import patch
from fk.game import read as gread
from fk.planner import checkpoints as cp,record
from fk.cli import main

def compatible(leaves,snapshot,tick,plan=None):
    """Reject additions that should already have started before this tick.

    FK checks already-started statements. An appended sequence tail
    cannot have acted if its original predecessor is still pending. A
    new parallel track has no such guarantee, regardless of nesting.
    """
    states={tuple(e['place']):e for e in snapshot}
    for place in leaves:
        if place in states:
            continue
        if not place or not place[-1] or plan is None:
            return False
        parent=place[:-1]
        block,_=cp.item_at(plan,parent)
        if getattr(block,'kind',None)!='seq':
            return False
        # For several new siblings, look back to the last original one.
        prior=next((states[parent+(i,)] for i in range(place[-1]-1,-1,-1)
                    if parent+(i,) in states),None)
        if prior is None or prior['done'] is not None:
            return False
    return True

def _snapshot(path):
    """Read the FK metadata first. Leave large event logs on disk for rejected prefixes."""
    data=bytearray()
    boundary=b', "record": ['
    with path.open('rb') as stream:
        while True:
            start=max(0,len(data)-len(boundary)+1)
            part=stream.read(262144)
            if not part:
                return json.loads(data)
            data.extend(part)
            off=data.find(boundary,start)
            if off!=-1:
                # FK writes record as the last top-level member. A quoted
                # occurrence inside a string is escaped by the JSON encoder.
                try:
                    meta=json.loads(data[:off]+b'}')
                except ValueError:
                    continue
                if 'snapshot' in meta and 'key' in meta:
                    return meta


def recent(plan,folder,*,base_dir='.'):
    leaves=[s.place for s in driver.Play(plan,0)._leaves()]
    # Most historical saves in this workspace belong to other starts. Read
    # only the tiny headers of recent candidates and validate newest tick first.
    paths=sorted(Path(cp._dir(folder)).glob(cp.PREFIX+'*.json'),
                 key=lambda p:p.stat().st_mtime,reverse=True)[:100]
    options=[]
    for path in paths:
        try:
            with path.open('rb') as f:header=f.read(256)
        except OSError:
            continue
        match=re.search(rb'"tick": (\d+), "start": (\d+)',header)
        if match:
            tick,start=map(int,match.groups())
            if plan.end and tick>plan.end[1]+(start if plan.end[0]=='at+' else 0):continue
            options.append((tick,start,path))
    for tick,start,path in sorted(options,reverse=True):
        try:
            data=_snapshot(path)
        except (OSError,ValueError):
            continue
        if not compatible(leaves,data['snapshot'],tick,plan):continue
        entries=[(tuple(e['place']),e['started'] is not None,e['done'] is not None)
                 for e in data['snapshot']]
        if cp._key(plan,entries,base_dir)!=data['key']:continue
        # A matching checkpoint can be replaced by an extending play.
        # Revalidate all metadata against the exact file supplying its history.
        try:
            with path.open(encoding='utf8') as f:full=json.load(f)
        except (OSError,ValueError):
            continue
        if any(full[k]!=data[k] for k in ('key','start','tick','save','snapshot')):continue
        if (tick,start)!=(full['tick'],full['start']):continue
        return cp.Checkpoint(full['save'],full['key'],tick,start,full['snapshot'],
                             record.from_rows(full['record']))
    return None

# 'when built' uses only cell, direction and ghost/deconstruction state.
# Reuse FK's actual Lua read, trimming off blueprint, wiring and inventory work.
# Full plan reads, pastes, lab checks and all simulation timings are unchanged.
driver=importlib.import_module('fk.planner.play')
_look=driver._look_of
_read=gread.read
_checked=set()

def positions(game,area):
    box=gread.area_of(area)
    tag=f'kw-look-{os.getpid()}'
    lua=gread.lua_read(game.surface,box,force=game.force,tag=tag)
    if not all(s in lua for s in ('if not AREA then','local rows, wires, wseen',
                                      'row.bp = bpat','helpers.write_file(')):
        return _read(game,area)
    script=(lua.split('if not AREA then')[0]
            +lua[lua.index('local rows, wires, wseen'):lua.index('row.bp = bpat')]
            +'rows[#rows+1]=row end end\n'
            +lua[lua.rindex('helpers.write_file('):])
    dump=game.read_output(script,tag,'read')
    return gread.from_rows(dump,box)

def field_look(game,play,row):
    if not play.pending_built():
        return _look(game,play,row)
    with patch.object(gread,'read',positions):
        observed=_look(game,play,row)
    if game.surface not in _checked:
        reference=_look(game,play,row)
        if observed!=reference:
            driver._look_of=_look
            print('Using standard FK observations. Reduced read differed.',flush=True)
            return reference
        _checked.add(game.surface)
        print('FK construction observation matched on',game.surface,flush=True)
    return observed

if __name__=='__main__':
    driver._look_of=field_look
    cp.resume_point=recent
    sys.exit(main(['sim','play','kilnway.plan','--folder','../.game/ember',
                   '--new-record','--record',*sys.argv[1:]]))
