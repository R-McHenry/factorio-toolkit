import json,sys
for l in open(r'C:\fk\.game\tern\plays\%s.jsonl'%(sys.argv[1] if len(sys.argv)>1 else 'ts'),encoding='utf-8'):
    if 'robots lr' in l:
        for x in json.loads(l)['changed']['lines']: print(x.replace('\\n','\n'))
