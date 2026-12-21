"""Cross under red circuits and the mall to feed all six processors."""
import sys
from fk.api import Catalog, Oracle, force, read_layout
from spine_build import Parts
from spine_check import verify


def build_acid():
    p = Parts()
    # Continue the tee at (214,42). Drop two tiles at x222 so each
    # underground pair lands between the occupied rows of the mall.
    for x, end, y in [(215,221,42), (223,232,44), (233,242,44),
                      (243,252,44), (253,263,44), (264,272,44)]:
        p.put('pipe-to-ground',x,y,'W')
        p.put('pipe-to-ground',end,y,'E')
    for y in (42,43,44):
        p.put('pipe',222,y)
    p.put('pipe',273,44)
    for y,end in ((45,53),(54,61),(62,68)):
        p.put('pipe-to-ground',273,y,'N')
        p.put('pipe-to-ground',273,end,'S')
    p.save('kw_chipacid')


def clearance():
    cat = Catalog.load()
    cells = {cell:stem for stem,_,_,_,_,foot in verify(expansion=True) for cell in foot}
    for stem in ('kw_processors','kw_chipfeed','kw_frames','kw_framefeed',
                 'kw_berth','kw_packsteel','kw_violetfeed','kw_goldfeed',
                 'kw_ridgeway','kw_propellant','kw_chipacid'):
        layout = read_layout(stem+'.fkp')
        for entity in layout.entities.values():
            for cell in layout.cells(cat,entity):
                assert cell not in cells, (stem,cell,cells.get(cell))
                cells[cell] = stem
    assert cells[214,42]=='kw_framefeed' and cells[273,69]=='kw_processors'
    print('Acid route clear through all compiled footprints',flush=True)


def flow():
    # Isolated boundary fixture at the original starter acid tap. Nothing
    # is injected at the tee or anywhere near the two consumers.
    site = read_layout('kw_framefeed.fkp')
    more = [site.entity('source','pipe',2,-22)]
    for stem in ('kw_chipacid','kw_processors'):
        lay = read_layout(stem+'.fkp')
        for k,e in lay.entities.items():
            more.append(site.entity(stem+'/'+k,e.name,*lay.xy(e),lay.dir(e),e.attrs))
    with Oracle(name='kw-chipacid',research='none') as o:
        o.paste(site.with_entities(add=more))
        print(o._send("""rcon.print(game.get_surface('oracle').find_entity('pipe',{2.5,-21.5})
            .insert_fluid{name='sulfuric-acid',amount=5000})"""))
        o.advance(600)
        counts = o._send("""local s=game.get_surface('oracle')
            local function filled(n,x,y)
                local e=s.find_entity(n,{x+.5,y+.5})
                return e.get_fluid_count('sulfuric-acid')>0 and 1 or 0
            end
            local ok=0
            for y=71,91,4 do ok=ok+filled('assembling-machine-2',270,y) end
            rcon.print(ok..' '..filled('chemical-plant',200,84))""").strip()
        if counts!='6 1':
            print(o._send("""local s=game.get_surface('oracle')
                local t={}
                for _,v in ipairs{{2,-22},{2,-32},{201,-32},{201,42},{214,42},{273,44},{273,69},{273,91}} do
                  local e=s.find_entity('pipe',{v[1]+.5,v[2]+.5})
                  table.insert(t,{v,e.get_fluid_count('sulfuric-acid'),e.status})
                end
                rcon.print(helpers.table_to_json(t))"""))
        assert counts=='6 1', counts
        print('Starter tap supplies six processors and the battery plant')


if __name__=='__main__':
    force(research='none')
    build_acid()
    clearance()
    if '--test' in sys.argv:
        flow()
