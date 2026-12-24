"""hubs.py PLAY: what hub.lua and tanks.lua said in a bench play"""
import json,sys,re
for l in open(f'C:/fk/.game/tern-bench/plays/{sys.argv[1]}.jsonl'):
    if 'S1 st' in l or 'storage-tank' in l:
        d=json.loads(l)
        def w(o):
            if isinstance(o,str):
                if 'S1 st' in o or 'storage-tank ' in o and '|' in o: print((d.get('tick') or d.get('at') or 0),o[:int(sys.argv[2]) if len(sys.argv)>2 else 900])
            elif isinstance(o,dict): [w(v) for v in o.values()]
            elif isinstance(o,list): [w(v) for v in o]
        w(d)
