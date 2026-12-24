"""prune.py HH:MM: my own play's checkpoints (and their save states) written before that time today go; named saves stay"""
import glob,os,sys,time
h,m=map(int,sys.argv[1].split(':')); n=time.localtime(); t=time.mktime((n.tm_year,n.tm_mon,n.tm_mday,h,m,0,0,0,-1)); c=0
for f in glob.glob('C:/fk/.game/tern/checkpoints/play-*.json'):
    if os.path.getmtime(f)<t:
        z='C:/fk/.game/tern/planner/write/saves/'+os.path.basename(f)[:-5]+'.zip'
        os.remove(f); c+=1
        if os.path.exists(z): os.remove(z)
print(c,'gone',len(glob.glob('C:/fk/.game/tern/checkpoints/play-*.json')),'left')
