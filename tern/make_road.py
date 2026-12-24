from tern import *
from fk.layout.record import WireRec
force(research="none")
W=load_world('b9')
def chain(name,stands,pts):
    """a part whose own poles hang in a chain from one that stands, and name no other"""
    W.gone({p for p in pts[1:] if p in W.cells}); W.part(name,name+'.fk',poles=False)
    l=W.parts[name]; at={tuple(l.xy(e)):k for k,e in l.entities.items() if 'electric-pole' in e.name}
    l=l.with_entities(add=[l.entity('+stands/a','small-electric-pole',*stands)])._replace(covers=tuple(l.covers)+('stands',)); at[stands]='+stands/a'
    write_exact(l._replace(wires=tuple(WireRec('0','copper',at[a],at[b]) for a,b in zip(pts,pts[1:]))),os.path.join(HERE,'out',name+'.fkp'))
W.part('b_road','b_road.fk',pole='small-electric-pole',free=W.reserved)
chain('b_mid',(74,26),[(74,26),(74,33),(74,40)])
chain('b_depot',(121,22),[(121,22),(127,24),(133,24),(137,24),(144,24),(148,27)])
W.part('b_gunsa','b_gunsa.fk',poles=False)
W.part('b_gunsb','b_gunsb.fk',poles=False)
W.part('b_insreq','b_insreq.fk',pole='small-electric-pole',free=W.reserved)
W.gone({(21,36),(25,36),(33,36),(33,49)})
W.part('b_roadin','b_roadin.fk',poles=False)
W.part('b_milfeed','b_milfeed.fk',pole='small-electric-pole',free=W.reserved,over={(78,-5)})
save_world(W,'b10')
