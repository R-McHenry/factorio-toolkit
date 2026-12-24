"""latch.py: a time in front of every late block. A checkpoint fits a changed plan as long as every statement that had started keeps its
words, and a block's first `when` starts with the play: one word changed in the wait of a block that runs at 80m cost the whole replay. So
each block waits for the clock first and for its condition after. `latch.json` holds the minutes by the first two things a block does"""
import json,os,re
def blocks(t):
    """the top-level blocks: (first line, last line) in order"""
    L=t.split('\n'); out=[]; i=0
    while i<len(L):
        if L[i].startswith('['):
            j=i
            while L[j]!=']': j+=1
            out.append((i,j)); i=j
        i+=1
    return L,out
def act(l):
    l=re.sub(r'^\s*(\[\s*)?(\w+: )?','',l).strip()
    return None if not l or l.startswith(('#','when ','at ',']')) else l
def times(files):
    T={}
    for f in files:
        for l in open(f,encoding='utf-8',errors='replace'):
            m=re.match(r'\[ *\d+\] +(?:(\d+)h)?(\d+)m(?:(\d+)s)? +tick +\d+  (.*)',l)
            if m: k=m[4].strip(); t=int(m[1] or 0)*60+int(m[2]); T[k]=min(t,T.get(k,999))
    return T
def clock(L,b):
    """a piece's clock (`TAGt: paste nil` and nothing else): its tag, or None"""
    q=[l.strip() for l in L[b[0]+1:b[1]] if l.strip() and not l.strip().startswith('#')]
    m=len(q)==2 and re.fullmatch(r'([a-z]+?)(askt?|go)?\d*t\d*: paste out/nil\.fkp @0,0 ghosts',q[1]); return m[1] if m else None
EARLY=('wfe','field','blu','efs'); PAD=220
def key(L,b):
    """a block by the first thing it does, whatever it waits for and wherever it stands"""
    q=[x for x in map(act,L[b[0]:b[1]]) if x]; return (q[0] if q else '')+(' | '+q[1] if len(q)>1 else '')
def latch(t):
    """the latched plan; the clocks' stretch is filled up to PAD blocks, so that one site more does not move what follows"""
    M=json.load(open('latch.json')); L,B=blocks(t); todo=[]; last=None; c=0
    for b in B:
        k=clock(L,b)
        if k: todo.append((b,35 if k in EARLY else 60)); last=b if 'v1' not in k and not k.startswith('v') else last; c+=not k.startswith('v'); continue
        todo.append((b,M.get(key(L,b),0)))
    have={key(L,b) for b,_ in todo}
    for k in M:
        if k not in have: print('latch: stale, the block has another start now:',M[k],k[:110])
    for (i,j),m in reversed(todo):
        if (i,j)==last: L[j]+=('\n[ when time >= 60m\n  when time >= 99h\n  paste out/nil.fkp @0,0 ghosts\n]')*(PAD-c)
        if m and L[i].startswith('[ when '): L[i]=f'[ when time >= {m}m\n  '+L[i][2:]
    return '\n'.join(L)
