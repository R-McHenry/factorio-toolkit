import json,sys,collections
c=json.load(open('fk/fk/facts/data/packs/bobang/catalog.json')); R={r['name']:r for r in c['recipes']}; E={e['name']:e for e in c['entities']}
by=collections.defaultdict(list)
for r in c['recipes']:
    if 'recycling' in r['name'] or r.get('hidden'): continue
    for p in r['products']: by[p['name']].append(r['name'])
def show(n):
    r=R[n]; f=lambda v:' + '.join(f"{x['amount'] if 'amount' in x else (x.get('amount_min'),x.get('amount_max'))}{'*%g'%x['probability'] if x.get('probability',1)!=1 else ''} {x['name']}{'~' if x['type']=='fluid' else ''}" for x in v)
    return f"{n} [{','.join(r['categories'])}] {r['energy']}s en={r['enabled']}: {f(r['ingredients'])} -> {f(r['products'])}"
if __name__=='__main__':
    for i in sys.argv[1:]:
        print('==',i)
        for n in by[i][:14]: print('  ',show(n))
