"""Put the drawings and picture sizes into page.html and write index.html."""
from PIL import Image; import json,glob,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
t=open('page.html').read(); S={os.path.basename(f)[:-5]:Image.open(f).size for f in glob.glob('img/*.webp')}
svg=lambda f,c,a: open(f).read().replace('<svg ',f'<svg class="{c}" role="img" aria-label="{a}" ',1)
t=t.replace('%%SHIP%%',svg('ship.svg','ship','Top view of the ship, bow at the top')).replace('%%BASE%%',svg('m4.svg','map','Map of the rocket parts factory')).replace('%%SIZES%%',json.dumps(S)); open('index.html','w').write(t)
