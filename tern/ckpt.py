"""ckpt.py MINUTES NAME: the last play's checkpoint nearest that minute, copied to the bench as NAME (several histories share a
tick: only what was written since the play's plan was)"""
import json,glob,shutil,sys,os
t=float(sys.argv[1])*3600; since=os.path.getmtime('C:/fk/tern/ts.plan')-5; L=[]
lo,hi=(float(sys.argv[3]),float(sys.argv[4])) if len(sys.argv)>4 else (0,9e9)   # an older play's: between these two times of writing
F=sorted(glob.glob('C:/fk/.game/tern/checkpoints/play-*.json'),key=os.path.getmtime,reverse=True)
for f in F:
    if not lo<=os.path.getmtime(f)<=hi: continue
    new=lo>0 or os.path.getmtime(f)>=since
    if not new and L: break
    z=f'C:/fk/.game/tern/planner/write/saves/{os.path.basename(f)[:-5]}.zip'
    if os.path.exists(z): k=int(json.load(open(f)).get('tick',0)); L.append((abs(k-t),k,z,new))
L.sort(); _,k,z,new=L[0]
shutil.copy(z,f'C:/fk/.game/tern-bench/planner/write/saves/{sys.argv[2]}.zip'); print(round(k/3600,2),z,'' if new else 'OLDER PLAY')
