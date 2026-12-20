"""Show physical startup in a private play record, including unfilled orders."""
from pathlib import Path
import argparse,json

def recipes(flow):
    for k,v in sorted((flow['plants'] or {}).items()):
        x,y=map(int,k.split(','))
        if x<116 or y<68:continue
        if isinstance(v,list):name,status,done=v[:3]
        else:name,status,done=[v[str(i)] for i in (1,2,3)]
        yield k,name,status,done

def milestones(flows):
    seen={}
    for f in sorted(flows,key=lambda f:f['minute']):
        def mark(event):
            seen.setdefault(event,f['minute'])
        for region in ('east','north'):
            if f[region].get('working'):mark(region+' drills working')
        for metal in ('iron','steel','copper','second'):
            if f[metal].get('total'):mark(metal+' smelting')
        for k in ('115,60','115,63','115,66','132,69','142,55','174,57','214,68','218,68','222,68','228,68','230,74'):
            goods=f['belt'].get(k)
            if goods and goods!='absent':
                for name in goods:mark(name+' at '+k)
        for k,name,status,done in recipes(f):
            if done:mark(name+' crafted')
    for event,minute in seen.items():
        print('first seen %6.2fm'%minute,event)

def report(path):
    data=[json.loads(l) for l in path.read_text(encoding='utf8').splitlines() if l.strip()]
    samples=[r for r in data if r['row']=='interval']
    if not samples:print('Awaiting first interval');return
    sample=samples[-1]
    print('minute',sample['tick']/3600,'robots',sample['robots'],'ghosts',sum(sample['ghosts'].values()))
    print('remaining',sample['ghosts'])
    print('construction items made since start',dict((k,n-samples[0]['made'].get(k,0)) for k,n in sample['made'].items() if k in sample['ghosts']))
    print('losses',sample['alerts'].get('lost'))
    print('defense output',{k:sample['made'].get(k,0) for k in ['gun-turret','firearm-magazine','land-mine']})
    print('defense standing', {k:sample['stands'].get(k,0) for k in ['gun-turret','land-mine']},'magazines owed',sample['owed'].get('firearm-magazine',0))
    flows=[]
    for r in data:
        change=r.get('changed')
        if not change:continue
        if r.get('built') and 'paste ' in r['words'] and any(s in r['words'] for s in ['kw_', 'sb_', 'kilnway_', 'gt_']):
            print(f"{r['built']/3600:.2f}",r.get('name'),r['words'].split()[1])
        for f in change['findings']:
            if f['code'] not in ('carry-waits','carry-short'):print('issue',r['line'],f['code'],f['msg'][:120])
        if 'sb_flow.lua' in r['words']:
            for line in change.get('lines',[]):
                if 'kilnway' in line:flows.append(json.loads(line)['kilnway'])
    if not flows:return
    milestones(flows)
    a=max(flows,key=lambda f:f['minute'])
    print('last inspection',round(a['minute'],2))
    for k in ('ports','east','north','iron','steel','copper','fuel','missing'):print(k,a.get(k))
    print('loaded', {k:v for k,v in a['belt'].items() if v and v!='absent'})
    for plant in recipes(a):print(*plant)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('record')
    report(Path('../.game/ember/plays')/(p.parse_args().record+'.jsonl'))
