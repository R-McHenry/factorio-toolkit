"""Render one physical read from an FK play. No plan overlay."""
import json,sys
from pathlib import Path
from collections import Counter
from html import escape

def load_site(record):
    with Path('../.game/ember/plays',record+'.jsonl').open() as f:
        rows=[json.loads(l) for l in f if '"view"' in l]
    row=[r for r in rows if r['row']=='view' and r['words'].startswith('read ')][-1]
    site={}
    for k,v in row['result']['seen'].items():
        x,y,n=k.split('/')[-1].split(',')
        site[int(x),int(y),n.split('#')[0]]=v
    return row['tick'],site

def draw(record,output='Kilnway-site.svg'):
    tick,site=load_site(record)
    if not any(x>=82 and y>=24 for x,y,n in site):
        raise ValueError("No district inspection yet. Use the 124m50s read.")
    area={(x,y,n):s for (x,y,n),s in site.items() if 82<=x<=232 and 24<=y<=109}
    def actual(s):return s['state']=='standing'
    built=Counter(n for (x,y,n),s in area.items() if actual(s))
    ghosts=Counter(n for (x,y,n),s in area.items() if not actual(s))
    print(tick/3600,built,ghosts)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1050" viewBox="0 0 1600 1050" font-family="Segoe UI, sans-serif">']
    def text(x,y,t,size=17,c='#e8f3fb'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{escape(t)}</text>')
    def box(x,y,w,h,c,r=1):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
    box(0,0,1600,1050,'#0a1520')
    text(42,55,'Kilnway   /   On-site construction',33)
    text(42,89,f'Game clock   {tick//216000}h{tick//3600%60:02}m{tick//60%60:02}s     •     {record}     •     Nauvis',17,'#9bb8cd')
    for i,(n,c) in enumerate([('Working machine','#59e2aa'),('Standing','#709fc6'),('Waiting to build','#324457'),('Loaded belt','#fcbb61')]):
        x=810+190*i
        box(x,47,12,12,c,3)
        text(x+20,59,n,16)
    def X(x):return 50+(x-82)*10
    def Y(y):return 143+(y-24)*10
    for x,n in [(88,'Iron'),(102,'Copper'),(114,'Steel')]:text(X(x),122,n)
    for x,n in [(117,'Construction'),(143,'Circuits'),(158,'Engines'),(177,'Oil equipment'),(213,'Blue science')]:text(X(x),1030,n)
    for x in [116,142,157,174,213]:box(X(x)-6,Y(68)-4,1,418,'#304054')
    for (x,y,n),s in area.items():
        a,b=X(x),Y(y)
        w=1
        if 'assembling-machine' in n or 'mining-drill' in n:w=3
        if n=='steel-furnace':w=2
        if n=='roboport':w=4
        a-=w//2*10
        b-=w//2*10
        if n=='splitter':b-=10
        size=w*10-1
        c='#709fc6' if actual(s) else '#324457'
        if w>1 and s['doing']=='working':c='#59e2aa'
        if 'belt' in n and s['holds']:c='#fcbb61'
        if 'inserter' in n or 'pole' in n:a+=2;b+=2;size=5
        tip=f"{n} ({x},{y})   {s['state']}   {s['doing']}   {s['holds']}"
        out.append('<g><title>'+escape(tip)+'</title>')
        box(a,b,size,19 if n=='splitter' else size,c,2 if w>1 else 1)
        out.append('</g>')
    text(600,170,'Construction orders in the pictured district',23)
    for i,n in enumerate(['steel-furnace','assembling-machine-2','splitter','underground-belt','transport-belt','inserter','roboport']):
        x=600+365*(i//4)
        y=210+i%4*31
        text(x,y,n.replace('-',' ').capitalize(),17,'#a4bed1')
        text(x+215,y,f'{built[n]} / {built[n]+ghosts[n]}',18)
    text(600,352,'Hover over a tile for its coordinates, status and contents.',16,'#92aabc')
    out.append('</svg>')
    Path(output).write_text('\n'.join(out)+'\n',encoding='utf8')

if __name__=='__main__':draw(*sys.argv[1:])
