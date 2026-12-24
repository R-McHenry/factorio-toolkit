import json,sys
f="C:/fk/.game/spine/plays/spine.jsonl"; a0=float(sys.argv[1]); 
rows=[json.loads(l) for l in open(f,encoding="utf8") if '"interval"' in l]
its=["iron-plate","copper-plate","steel-plate","electronic-circuit","advanced-circuit","chemical-science-pack","processing-unit"]
print("h    ",*[i[:8].rjust(8) for i in its],"   MW robots ports rc")
a=None
for r in rows:
    if r["tick"]<a0*216000: a=r; continue
    if a and r["tick"]-a["tick"]>=43200:
        d=(r["tick"]-a["tick"])/3600
        g=r["ghosts"] or {}
        print(f"{r['tick']/216000:5.2f}",*[f"{(r['made'].get(i,0)-a['made'].get(i,0))/d:8.1f}" for i in its],f"{(r['power']['0']['made']-a['power']['0']['made'])/(d*60)/1e6:6.1f} {r['power']['0'].get('met',1):.2f}",r["robots"],r["stock"].get("roboport"),r["stock"].get("advanced-circuit"),{k:v for k,v in sorted(g.items(),key=lambda x:-x[1])[:3]})
        a=r
