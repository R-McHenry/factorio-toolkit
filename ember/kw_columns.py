"""Compare two compiled drawings at one scale and count their actual science belts."""
from pathlib import Path
import re,subprocess
BASE='3944b3b'
def data(path,rev):
    if rev:
        return subprocess.check_output(['git','show',rev+':./'+path],encoding='utf-8')
    return Path(path).read_text(encoding='utf-8')

def stats(rev):
    names='packsteel violetfeed goldfeed framefeed frames yellow purple'.split()
    rows='\n'.join(data('kw_'+n+'.fkp',rev) for n in names)
    def count(pattern):return len(re.findall(r'^e \S+ '+pattern,rows,re.M))
    return (count(r'transport-belt \S+ .'),count(r'transport-belt \S+ [EW]'),
            count(r'underground-belt \S+ . ug=in'),count(r'splitter \S+ .'))

out=['<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="1250" viewBox="0 0 2000 1250" font-family="Segoe UI,sans-serif"><rect width="2000" height="1250" fill="#0c1721"/>']
def text(x,y,msg,size,color,weight=400):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{msg}</text>')
text(44,53,'KILNWAY    /    SOUTH OF THE LAUNCH BUS',21,'#69dbc0',600)
text(42,107,'Purple and yellow science',46,'#e8f1f6',650)
for i,(rev,title) in enumerate([(BASE,'Previous layout'),(None,'Shared machine centre lines')]):
    ox=42+976*i
    color=['#a7bdcc','#69dbc0'][i]
    text(ox,171,title,28,color,600)
    n,h,u,k=stats(rev)
    print(title,n,h,u,k)
    text(ox,208,f'{n} belts   ·   {h} horizontal   ·   {u} underground pairs   ·   {k} splitter'+('s' if k!=1 else ''),21,'#dfebf0')
    svg=data('Kilnway-science.svg',rev)
    # The two maps share the grid origin, 12 px tile scale and 10-tile grid.
    out.append(f'<svg x="{ox}" y="232" width="936" height="865" viewBox="132 206 1050 971">')
    out.append(svg[svg.index('<rect x="48" y="140"'):svg.index('<rect x="1204" y="140"')])
    out.append('</svg>')
for x,name,c in [(44,'Frame line','#69dbc0'),(290,'Yellow','#ffda72'),(480,'Purple','#ce9fff'),(672,'Steel','#85c6ff'),(848,'Stone and brick','#e9a574'),(1140,'Surrounding factory','#718b9b')]:
    out.append(f'<rect x="{x}" y="1128" width="20" height="20" rx="3" fill="{c}"/>')
    text(x+33,1146,name,21,'#e8f1f6')
text(44,1204,'Both maps use the same scale. Counts include the seven science and supply layouts and exclude the shared bus and the upstream quarry.',21,'#a7bdcc')
out.append('</svg>')
Path('Kilnway-columns.svg').write_text('\n'.join(out)+'\n',encoding='utf-8')
