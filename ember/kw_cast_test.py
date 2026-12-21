"""Supply raw ore and coal to the complete eastern steel works in Factorio."""
from fk.api import Oracle,read_layout
from kw_cast import STEMS


def fixture():
    site=read_layout(STEMS[0]+'.fkp')
    parts=[]
    for name in STEMS[1:]:
        l=read_layout(name+'.fkp')
        for k,e in l.entities.items():
            parts.append(site.entity(name+'/'+k,e.name,*l.xy(e),l.dir(e),e.attrs))
    fill=[]
    empty=[]
    def add(n,x,y,d=None):
        parts.append(site.entity('fixture/'+str((x,y)),n,x,y,d))
    def line(x,y,dx,dy,n=21,product='iron-ore'):
        for i in range(n):
            a,b=x-i*dx,y-i*dy
            add('transport-belt',a,b,{(0,1):8,(1,0):4,(-1,0):12,(0,-1):0}[dx,dy])
            if i%2 or i<2:continue
            for side in (1,-1):
                fx,fy=side*dy,side*dx
                add('steel-chest',a+2*fx,b+2*fy)
                add('fast-inserter',a+fx,b+fy,{(0,-1):0,(0,1):8,(1,0):4,(-1,0):12}[fx,fy])
                fill.append((a+2*fx,b+2*fy,product))
    line(419,-86,1,0,13,'coal')
    line(500,-85,-1,0)
    line(501,-65,-1,0)
    add('transport-belt',500,-65,0)
    line(455,-96,0,1)
    for x in range(446,454):add('transport-belt',x,-96,4)
    add('transport-belt',454,-96,8)
    line(446,-97,0,1)
    for x in range(390,411):
        add('transport-belt',x,-46,12)
        if x%2:continue
        for d in (-1,1):
            add('fast-inserter',x,-46+d,0 if d==1 else 8)
            add('steel-chest',x,-46+2*d)
            empty.append((x,-46+2*d))
    return site.with_entities(add=parts),fill,empty


def run():
    layout,fill,empty=fixture()
    with Oracle(name='kw-cast-test',research='none') as game:
        game.paste(layout)
        def lua(s):
            return game._send("""local s=game.get_surface('oracle')
            local function bin(x,y) return s.find_entity('steel-chest',{x+.5,y+.5}) end
            """+s)
        lua(''.join(f"bin({x},{y}).insert{{name='{name}',count=2300}}\n" for x,y,name in fill))
        def count():
            return int(lua("rcon.print(0"+''.join(f"+bin({x},{y}).get_item_count('steel-plate')" for x,y in empty)+")"))
        import sys
        if '--debug' in sys.argv:
            game.advance(7200)
            print(lua("""local r={}
            for _,e in pairs(s.find_entities_filtered{area={{417,-98},{499,-68}}}) do
              local x,y=math.floor(e.position.x),math.floor(e.position.y)
              if e.type=='transport-belt' or e.type=='underground-belt' or e.type=='splitter' then
                local v={}
                for i=1,e.get_max_transport_line_index() do
                  local l=e.get_transport_line(i)
                  for k=1,#l do v[l[k].name]=(v[l[k].name] or 0)+1 end
                end
                if x<=439 or x==451 or x==455 then r[tostring(x)..','..tostring(y)]=v end
              end
            end
            rcon.print(helpers.table_to_json(r))"""))
            return
        prev=0
        for m in range(1,10):
            game.advance(3600)
            q=count()
            print(m,q,q-prev,flush=True)
            prev=q
            if m==5:start=q
        rate=(q-start)/4
        print('Steel plates/min delivered',rate)
        print(lua("""local stats={}
        for _,f in pairs(s.find_entities_filtered{type='furnace'}) do
           local x=math.floor((f.position.x-421)/20)+1
           local k=tostring(x)..'/'..tostring(f.get_recipe() and f.get_recipe().name or 'idle')
           if not stats[k] then stats[k]={n=0,min=9999,finished=0} end
           local t=stats[k]
           t.n=t.n+1 t.min=math.min(t.min,f.products_finished) t.finished=t.finished+f.products_finished
        end
        rcon.print(helpers.table_to_json(stats))"""))
        assert rate>=680,rate


if __name__=='__main__':run()
