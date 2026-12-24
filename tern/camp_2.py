"""the landmine campaign: at each nest one round of mines from outside, a second from closer in"""
STOPS={'a':[(87,-229),(87,-236)],'b':[(92,-271),(92,-280)],'c':[(224,-238),(224,-246)],'h':[(478,-232),(478,-243)],'f':[(501,-166),(501,-177)],'e':[(488,-62),(488,-55)],
       'd':[(-222,-150)],'w':[(-340,-16),(-346,-16)],
       # (the young nest between, where the swarms gather that come to the base: a ring close in and a ring for what lies about it)
       'g':[(-203,-10),(-207,-6)],
       # settlers of the 54th to 60th minute, sixty tiles from the northern copper: they took its guns by 78m and its power by 88m, and the
       # base's circuits halved
       'n':[(-22,-198),(-27,-206)]}
def camp(nests,first=17,second=20):
    o=[]
    for n in nests:
        for k,(x,y) in enumerate(STOPS[n]):
            o+=[f'  game --file spider.lua go {x},{y}','  when arrived kit-spider',f'  paste out/mines_{n}.fkp @0,0 ghosts',f'  at +{second if k else first}s']
        # what mines are left lie where nothing comes any more
    return '\n'.join(o)
if __name__=='__main__':
    o="from bench0\n[ game --file spider.lua requests clear trash=no\n  at +1s\n  game --file fillm.lua\n  game --file spider.lua go 87,-200\n"+camp('abchfe')+"\n  game --file nestn.lua\n]\non s repeat 20s when time >= 1s do game --file nestn.lua\nend +6m30s\n"
    open('mine2.plan','w').write(o)
