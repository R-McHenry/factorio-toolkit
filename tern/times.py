import json,re,sys
f=sys.argv[1] if len(sys.argv)>1 else r'C:\fk\.game\tern\plays\ts.jsonl'; pat=sys.argv[2] if len(sys.argv)>2 else r'paste out/([ob]_\w+)'
o=[]
for l in open(f,encoding='utf-8'):
    r=json.loads(l)
    if r.get('row')!='action': continue
    m=re.search(pat,r['words'])
    if m:
        b=r.get('built'); s=r.get('started'); d=r.get('done')
        t=lambda k:'%d:%02d'%(k//3600,k//60%60) if k else '-'
        o.append(f"{m.group(1)} {t(d)}")
print('; '.join(o))
