# aside.py HOURS FOLDER : checkpoints later than that hour go into FOLDER/aside, out of the resume's sight
import json,glob,os,sys
h,d=float(sys.argv[1]),sys.argv[2]; os.makedirs(d+"/aside",exist_ok=True)
for f in glob.glob(d+"/play-*.json"):
    try: t=json.load(open(f)).get("tick")
    except Exception as x: print(f,x); continue
    if t and t>h*216000:
        k=os.path.basename(f)[:-5]; print(k,t/216000)
        for g in glob.glob(d+"/"+k+"*"): os.replace(g,d+"/aside/"+os.path.basename(g))
