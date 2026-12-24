"""fastlook.py: the player's look, lean. What `built NAME` asks is which of the pasted cells still hold a ghost, which stand and
which way; fk's own look reads everything a blueprint would tell of every entity in the box round them all (wires, belts'
contents, recipes), two thirds of the time a play takes. This reads name, place, direction and state, only in the chunks that
hold a pending cell, and gives the same sets. The game is not touched. FKCHECK=1 compares each look with fk's own."""
import os
import fk.planner.play as P
from fk.geom import boundary
from fk.facts.catalog import Catalog
_orig=P._look_of; _cat=[None]; _cell={}
LUA="""local s,f=game.get_surface('%s'),game.forces['%s'] local SKIP={['construction-robot']=1,['logistic-robot']=1,['combat-robot']=1,character=1,['item-request-proxy']=1,['item-entity']=1,corpse=1,['character-corpse']=1,['tile-ghost']=1,['deconstructible-tile-proxy']=1,['highlight-box']=1}
local o={} for _,c in pairs{%s} do for _,e in pairs(s.find_entities_filtered{area={{c[1]*32,c[2]*32},{c[1]*32+32,c[2]*32+32}},force=f}) do if not SKIP[e.type] then local g=e.type=='entity-ghost' local p=e.position
o[#o+1]=(g and e.ghost_name or e.name)..'|'..p.x..'|'..p.y..'|'..e.direction..'|'..(g and 'g' or e.to_be_deconstructed() and 'd' or 's') end end end
helpers.write_file('fk/%s.json',helpers.table_to_json({r=table.concat(o,';')}),false) rcon.print(#o)"""
def cell(name,x,y,d):
    k=(name,x,y,d)
    if k not in _cell:
        c=_cat[0]
        if c is None: c=_cat[0]=Catalog.load()
        try:
            if not c.has_entity(name) or c.is_rail(name): raise ValueError
            size=c.size(name); _cell[k]=tuple(boundary.from_game(float(x),float(y),size,int(d) if size!=(1,1) else None))
        except ValueError: _cell[k]=None
    return _cell[k]
def sets(game,pend):
    gh,st,fa=set(),set(),set(); by={}
    for c,_n in pend: by.setdefault(c[2] if len(c)>2 else None,set()).add((c[0]//32,c[1]//32))
    for surface,ch in by.items():
        # (an entity's origin cell can lie in the next chunk to the cells it covers: the area read is by what it covers, so
        # the chunk of the origin always holds a part of it)
        tag=f'look-{os.getpid()}'; g=P.on_surface(game,surface)
        r=g.read_output(LUA%(g.surface,g.force,','.join('{%d,%d}'%c for c in ch),tag),tag,'look')['r']; t=(surface,) if surface else ()
        for w in r.split(';') if r else ():
            n,x,y,d,s=w.split('|'); c=cell(n,x,y,d)
            if c is None: continue
            c=c+t
            if s=='g': gh.add((c,n)); continue
            st.add((c,n))
            if s=='s': fa.add((c,n,int(d)))
    return frozenset(gh),frozenset(st),frozenset(fa)
class _P:            # the play with nothing pending, for the rest of fk's look
    def __init__(s,p): s._p=p
    def pending_built(s): return frozenset()
    def __getattr__(s,k): return getattr(s._p,k)
import dataclasses
def look_of(game,play_,row):
    pend=play_.pending_built(); base=_orig(game,_P(play_),row)
    if not pend: return base
    gh,st,fa=sets(game,pend)
    if os.environ.get('FKCHECK'):
        full=_orig(game,play_,row); pc={c for c,_ in pend}
        for a,b,w in ((gh,full.ghost_cells,'ghost'),(st,full.standing_cells,'standing'),(fa,full.standing_facing,'facing')):
            x={e for e in a if e[0] in pc}; y={e for e in b if e[0] in pc}
            print('check',w,len(x),'same' if x==y else ('DIFFERS',list(x^y)[:5]),flush=True)
    return dataclasses.replace(base,ghost_cells=gh,standing_cells=st,standing_facing=fa)
P._look_of=look_of
