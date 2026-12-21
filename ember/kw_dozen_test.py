"""Exercise both 12-machine rows together in an isolated Factorio oracle."""
from fk.api import Oracle, read_layout


def pair():
    site=read_layout('kw_violet12.fkp')
    more=[]
    feeds=[]
    def place(n,x,y,d=None):
        more.append(site.entity('fixture/'+str((x,y)),n,x,y,d))
    def feed(x,y,dx,dy,item):
        place('steel-chest',x,y)
        place('fast-inserter',x+dx,y+dy,{(0,1):0,(0,-1):8,(1,0):12,(-1,0):4}[dx,dy])
        feeds.append((x,y,item))
    def copy(stem,take):
        l=read_layout(stem+'.fkp')
        for key,e in l.entities.items():
            if take(*l.xy(e)):
                more.append(site.entity(stem+'/'+key,e.name,*l.xy(e),l.dir(e),e.attrs))
    copy('kw_gold12',lambda x,y:True)
    # Original stone, brick and iron turns including the underground crossings.
    copy('kw_violet12_feed',lambda x,y: (y in (106,107,112) and 236<=x<=248)
                                 or (x==247 and 108<=y<=114))
    for x in (236,238,240,242,244):
        feed(x,104,0,1,'stone')
        feed(x,109,0,-1,'stone-brick')
        feed(x,114,0,-1,'iron-plate')
    for x,item in [(250,'advanced-circuit'),(255,'productivity-module'),(257,'steel-plate')]:
        for y in range(95,105):place('transport-belt',x,y,8)
        for y in (95,97,99,101,103):
            side=1 if x==257 else -1
            feed(x+2*side,y,-side,0,item)
    for y in range(86,95):place('transport-belt',257,y,8)
    for y in (86,88,90,92):feed(255,y,1,0,'steel-plate')
    for x,y0 in [(236,123),(243,122)]:
        for y in range(116,y0):place('transport-belt',x,y,8)
    for y in (116,118,120):
        feed(234,y,1,0,'flying-robot-frame')
        feed(238,y,-1,0,'low-density-structure')
        feed(245,y,-1,0,'processing-unit')
    return site.with_entities(add=more),feeds


def run():
    layout,feeds=pair()
    with Oracle(name='kw-dozen',research='none') as game:
        game.paste(layout)
        def lua(s):
            return game._send("""local s=game.get_surface('oracle')
            local function bin(x,y) return s.find_entity('steel-chest',{x+.5,y+.5}) end
            """+s)
        lua(''.join(f"bin({x},{y}).insert{{name='{name}',count=2400}}\n" for x,y,name in feeds))
        def totals():
            return tuple(map(int,lua("""rcon.print(bin(254,138).get_item_count('production-science-pack')..' '..bin(242,134).get_item_count('utility-science-pack'))""").split()))
        for m in range(1,11):
            game.advance(3600)
            if m==6:start=totals()
            print('Minute',m,totals(),flush=True)
        rates=[(b-a)/4 for a,b in zip(start,totals())]
        print('Purple and yellow per minute over final four minutes',rates,flush=True)
        if min(rates)<72:
            print(lua("""local r={}
            for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
              local item=e.get_recipe().name
              local c=r[item] or {}
              local h={}
              if item~='utility-science-pack' and item~='production-science-pack' then
                for _,k in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do h[k.name]=k.count end
              end
              c[#c+1]={e.position.y,e.products_finished,h}
              r[item]=c
            end
            rcon.print(helpers.table_to_json(r))"""))
        assert min(rates)>=72,rates


if __name__=='__main__':run()
