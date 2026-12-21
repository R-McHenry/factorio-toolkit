"""A self-contained view of the FK plan with named modules and actual footprints."""
import json,re
from pathlib import Path
from fk.api import Catalog,read_layout


def data():
    plan=Path("kilnway.plan").read_text()
    cat=Catalog.load()
    rows=[]
    names=[]
    later={(int(x),int(y),kind):item for x,y,kind,item in re.findall(r'^  recipe @(-?\d+),(-?\d+) ([\w-]+) ([\w-]+)$',plan,re.M)}
    for label,stem,i,j,suffix in re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if 'on platform' in suffix:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            tiles=l.cells(cat,e)
            x=min(a for a,b in tiles)
            y=min(b for a,b in tiles)
            w=1+max(a for a,b in tiles)-x
            h=1+max(b for a,b in tiles)-y
            recipe=dict(e.attrs).get('recipe','')
            if stem.startswith('kw_ordnance_') and not recipe:
                u,v=l.xy(e)
                recipe=later.get((u+int(i),v+int(j),e.name),'')
            key=(label,stem,e.name,recipe,l.dir(e) or 0)
            if key not in names:names.append(key)
            rows.append((x+int(i),y+int(j),w,h,names.index(key)))
    assert sum(names[k][3]=='production-science-pack' for *_,k in rows)==12
    assert sum(names[k][3]=='utility-science-pack' for *_,k in rows)==12
    from kw_rim import contains,loops
    terrain=json.loads(Path('kw_rim_survey.json').read_text())
    terrain['nests']=[v for v in terrain['nests'] if contains(*v[:2])]
    terrain['ring']=sum(map(len,loops()))
    terrain['posts']=sum(names[k][2]=='roboport' and names[k][1].startswith('kw_rim_') for *_,k in rows)
    return names,rows,terrain


PAGE="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kilnway · District atlas</title>
<style>
*{box-sizing:border-box}body{margin:0;height:100vh;display:flex;flex-direction:column;background:#0b141e;color:#e1edf6;font:15px system-ui,sans-serif}header,footer{padding:16px 22px;background:#101e2b}h1{font-size:22px;margin:0 0 10px;letter-spacing:.2px}small{font-size:13px;color:#a4beda;font-weight:400}nav,.legend{display:flex;align-items:center;flex-wrap:wrap;gap:9px}button{background:#203345;color:#ccdeec;cursor:pointer;border:0;padding:8px 13px;border-radius:5px;font:inherit;font-size:14px}button[aria-pressed=true]{background:#69d9c0;color:#0b242e;font-weight:700}.legend{gap:14px;font-size:12px;margin-top:10px;color:#cdd8e5}.legend i{display:inline-block;width:9px;height:9px;margin-right:6px;border-radius:2px}main{flex:auto;position:relative;overflow:hidden}canvas{cursor:grab;touch-action:none;position:absolute;height:100%;width:100%}canvas:active{cursor:grabbing}footer{font-size:14px;padding:11px 21px;color:#b8cfe4;display:flex;gap:6px 20px;flex-wrap:wrap}strong{color:#73e4ce}#hint{margin-left:auto}#focus{font-variant-numeric:tabular-nums}
section{font-size:13px;display:flex;align-items:center;gap:8px 18px;flex-wrap:wrap;margin-top:12px;color:#c3d9e8}input{accent-color:#69d9c0;vertical-align:middle}#rimStats{margin-left:auto;color:#75ddce;letter-spacing:.1px}label{cursor:pointer}header{padding:12px 19px}button{font-size:13px;padding:7px 12px}@media(max-width:790px){.legend,#hint{display:none}nav{gap:4px}button{padding:4px 7px}#rimStats{margin:0}section{font-size:11px;gap:5px}footer{font-size:11px}}
</style>
<header><h1>Kilnway <small> &nbsp; / &nbsp; Planned construction on Nauvis &nbsp; · &nbsp; steady50_ninety</small></h1><nav></nav><div class="legend"></div><section><label><input id="reach" type="checkbox"> Construction range</label><label><input id="targets" type="checkbox" checked> Surveyed nests and worms</label><label><input id="builds" type="checkbox" checked> Factory</label><b id="rimStats"></b></section></header>
<main><canvas aria-label="Interactive construction plan"></canvas></main>
<footer><div id="focus"></div><div id="hint">Drag to pan · Scroll to zoom · Choose a district to reset</div></footer>
<script>
const [names,rows,field]=__FK__;
const tabs=[['Perimeter',-340,-354,636,294],['West works',-266,-262,12,119],['Ordnance',-18,-55,20,-19],['Labs',96,88,171,168],['Science',193,68,276,191],['Steel',407,-98,505,-40],['Eastern mines',307,-233,574,-29],['Copper and structures',269,-116,397,4],['Main bus',78,-12,322,134],['Starter',-90,-55,84,90]];
const key={'Purple':'#c89bff','Yellow':'#ffe179','Intermediates':'#69d9c0','Other machines':'#4595bf','Furnaces':'#ed9967','Mining':'#b78362','Belts':'#607589','Arms':'#98b9cd','Fluids':'#4a9ca3','Grid':'#b5a58d','Defence':'#fc7478'};
const legend=document.querySelector('.legend');for(const [k,v]of Object.entries(key))legend.insertAdjacentHTML('beforeend','<span><i style="background:'+v+'"></i>'+k+'</span>');
function shade([,s,n,r]){
if(r=='production-science-pack')return key.Purple;if(r=='utility-science-pack')return key.Yellow;
if(n.includes('belt')||n=='splitter')return key.Belts;
if(n.includes('inserter'))return key.Arms;
if(n=='land-mine'&&s.startsWith('kw_rim_line'))return '#7cebd5';
if(n.includes('pole')||n=='roboport')return key.Grid;
if(n.includes('furnace'))return key.Furnaces;if(n.includes('drill'))return key.Mining;
if(n.includes('pipe'))return key.Fluids;if(n.includes('mine')||n.includes('turret'))return key.Defence;
if(/rail|stick|engine|module|circuit|battery|structure|flying|processing/.test(r))return key.Intermediates;
return key['Other machines']}
const colours=names.map(shade),can=document.querySelector('canvas'),c=can.getContext('2d'),nav=document.querySelector('nav'),focusLabel=document.querySelector('#focus');
let w,h,z=1,X=0,Y=0,ix=0,drag,active=-1;
function select(j){ix=j;let [title,a,b,d,e]=tabs[j];z=Math.min((w-32)/(d-a),(h-32)/(e-b));X=w/2-z*(a+d)/2;Y=h/2-z*(b+e)/2;[...nav.children].forEach((b,k)=>b.setAttribute('aria-pressed',j==k));active=-1;draw()}
tabs.forEach((v,i)=>{let b=document.createElement('button');b.textContent=v[0];b.onclick=()=>select(i);nav.append(b)});
const toggle=id=>document.getElementById(id);
const posts=rows.filter(q=>names[q[4]][2]=='roboport');
const show=k=>toggle('builds').checked||names[k][1].startsWith('kw_rim_')||['roboport','land-mine','gun-turret'].includes(names[k][2]);
for(const id of ['reach','targets','builds'])toggle(id).onchange=()=>{active=-1;draw()};
toggle('rimStats').textContent=field.ring.toLocaleString()+' perimeter mines · 4 rows · '+field.posts+' new ports';
legend.insertAdjacentHTML('beforeend','<span><i style="background:#7cebd5"></i>Mine loop</span>');
function ground(){
 c.save();c.translate(X,Y);c.scale(z,z);
 c.fillStyle='#133857';for(const [a,b,d] of field.water)c.fillRect(a,b,d-a+1,1+.4/z);
 c.fillStyle='#675540';for(const [a,b,d,e] of field.cliffs)c.fillRect(a,b,d-a,e-b);
 c.lineWidth=.6/z;c.strokeStyle='#264253';c.beginPath();
 for(let a=-350;a<=650;a+=50){c.moveTo(a,-365);c.lineTo(a,315)}
 for(let a=-350;a<=300;a+=50){c.moveTo(-350,a);c.lineTo(650,a)}
 c.stroke();
 if(toggle('reach').checked){
 c.fillStyle='rgba(110,237,209,.07)';c.strokeStyle='rgba(110,237,209,.30)';c.lineWidth=.9/z;
 for(const [x,y] of posts){c.fillRect(x-53,y-53,110,110);c.strokeRect(x-53,y-53,110,110)}}
 c.restore()
}
function mark(){
 if(toggle('targets').checked)for(let [i,j,k] of field.nests){
 const a=(i+.5)*z+X,b=(j+.5)*z+Y,r=Math.max(2.1,Math.min(9,2.6*z));
 c.strokeStyle='#341621';c.lineWidth=1.1;c.fillStyle=k.endsWith('spawner')?'#ff885c':'#ffe0ab';c.beginPath();c.arc(a,b,r,0,2*Math.PI);c.fill();c.stroke()}
 if(ix!==0||z>2.6)return;
 c.font='600 11px system-ui';c.textAlign='center';
 for(const [s,i,j] of [['STONE',-218,-252],['WEST IRON',-138,109],['COPPER',6,-235],['STARTER',-32,112],['BUS',159,19],['LABS',144,182],['SCIENCE',243,175],['OIL',177,216],['URANIUM',421,148],['STEEL',473,-14],['EAST IRON',530,-105]]){
 const a=i*z+X,b=j*z+Y,d=c.measureText(s).width+13;c.fillStyle='#09131de8';c.fillRect(a-d/2,b-11,d,17);c.fillStyle='#d0dfea';c.fillText(s,a,b+1)}
}
function draw(){c.clearRect(0,0,w,h);ground();let n=0;let gap=Math.min(z*.08,.9);
 for(let i=0;i<rows.length;i++){let [a,b,d,e,k]=rows[i],x=a*z+X,y=b*z+Y;if(!show(k)||x>w||x+d*z<0||y>h||y+e*z<0)continue;n++;
 const [tag,s,item,r,dir]=names[k];c.fillStyle=i===active?'white':colours[k];c.fillRect(x+gap,y+gap,d*z-2*gap,e*z-2*gap);
 if(z>=6&&(item.includes('belt')||item.includes('inserter')||item=='splitter')){
 c.save();c.translate(x+z*d/2,y+z*e/2);c.rotate(Math.PI*dir/8+(item.includes('inserter')?Math.PI:0));c.beginPath();c.moveTo(-.25*z,.14*z);c.lineTo(0,-.17*z);c.lineTo(.25*z,.14*z);c.lineWidth=Math.max(1,z*.105);c.strokeStyle=item.includes('underground')?'#ffffff':'#162639';c.stroke();c.restore()}
 if(z>=10&&r&&d>=2){c.font='bold '+Math.min(16,z*.72)+'px system-ui';c.fillStyle='#0d2330';c.textAlign='center';c.fillText(r.split('-').map(a=>a[0].toUpperCase()).join(''),x+d*z/2,y+e*z/2+z*.2)}
 }
 mark();if(active<0){focusLabel.textContent=tabs[ix][0]+' · '+n.toLocaleString()+' planned placements in view · Point to a machine for its recipe';return}
 const [a,b,d,e,k]=rows[active],[tag,s,item,r]=names[k];focusLabel.textContent=(r?r+' · ':'')+item+' · '+s+'.fk · '+tag+' · ('+a+', '+b+')'}
can.onpointerdown=e=>{can.setPointerCapture(e.pointerId);drag=[e.clientX-X,e.clientY-Y]};
can.onpointerup=can.onpointercancel=()=>drag=null;
can.onpointermove=e=>{if(drag){X=e.clientX-drag[0];Y=e.clientY-drag[1];active=-1;draw();return}
 let x=(e.offsetX-X)/z,y=(e.offsetY-Y)/z,a=rows.findLastIndex(([i,j,d,f,k])=>show(k)&&i<=x&&x<i+d&&j<=y&&y<j+f);if(a!==active){active=a;draw()}};
can.onwheel=e=>{e.preventDefault();let q=Math.min(62,Math.max(.25,z*Math.exp(-e.deltaY*.0018)));X=e.offsetX-(e.offsetX-X)*q/z;Y=e.offsetY-(e.offsetY-Y)*q/z;z=q;active=-1;draw()};
function resize(){const d=window.devicePixelRatio||1;w=can.clientWidth;h=can.clientHeight;can.width=w*d;can.height=h*d;c.setTransform(d,0,0,d,0,0);select(ix)}
window.onresize=resize;resize()
</script></html>"""


if __name__=='__main__':
    entries=data()
    print(len(entries[1]),'planned placements from FK stamps')
    Path('Kilnway-atlas.html').write_text(PAGE.replace('__FK__',json.dumps(entries,separators=(',',':'))),encoding='utf8')
