from base import *
import os,sys
def S(f): 
    l=read_layout(f); return {(e.name,*l.xy(e)) for e in l.entities.values()}
T=os.environ["TMP"].replace("\\","/")
P=sys.argv[2] if len(sys.argv)>2 else "aquilo"; N={"aquilo":("aquilo","aquilo_west","aquilo_pad","aquilo_cells","aquilo_silo"),"fulgora":("scrap","fulgora")}[P]
old=set().union(*(S(T+f"/{sys.argv[1]}/{n}.fkp") for n in N)); new=set().union(*(S(f"out/{n}.fkp") for n in N))
gone=old-new; print(len(gone),len(new-old),sorted(new-old)[:80])
open(T+"/gone.lua","w").write("local s,n=game.surfaces."+P+",0 for _,q in pairs{"+",".join('{"%s",%d,%d}'%g for g in gone)+"} do for _,e in pairs(s.find_entities_filtered{position={q[2]+0.5,q[3]+0.5},radius=0.6,force='player'}) do if e.name==q[1] or e.type=='entity-ghost' and e.ghost_name==q[1] then e.destroy() n=n+1 end end end rcon.print(n)")
