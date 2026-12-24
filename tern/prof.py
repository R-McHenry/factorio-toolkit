import sys,threading,time,collections,os,traceback
C=collections.Counter(); L=collections.Counter(); T0=time.time()
main=threading.main_thread().ident
def samp():
    while time.time()-T0<90:
        time.sleep(.02); f=sys._current_frames().get(main); st=[]
        while f: st.append(f'{os.path.basename(f.f_code.co_filename)}:{f.f_code.co_name}:{f.f_lineno}'); f=f.f_back
        fk=[s for s in st if not s.startswith(('socket','threading','<fro'))]
        L[' < '.join(fk[:7])]+=1
        for s in set(x.rsplit(':',1)[0] for x in st): C[s]+=1
    with open('prof_s.txt','w') as o:
        for k,v in C.most_common(60): o.write(f'{v} {k}\n')
        o.write('\n')
        for k,v in L.most_common(40): o.write(f'{v} {k}\n')
    os._exit(0)
threading.Thread(target=samp,daemon=True).start()
sys.argv=['play_b.py','prof.plan']; exec(compile(open('play_b.py').read(),'play_b.py','exec'))
