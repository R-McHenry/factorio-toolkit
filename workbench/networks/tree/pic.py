"""Pictures: python3.12 pic.py OUT SCALE NAME ... -> OUT.html, OUT.png (names as in designs.py)."""
import sys, designs, draw, blockplan as bp, siteplan as sp, subprocess, os, html
KEY = '''<p style="font:15px sans-serif;margin:12px 14px 4px;color:#1b1f24;max-width:1150px"><b style="color:#c98a1b">Gold track</b>: a train may wait here. <b style="color:#5b6470">Grey track</b>: it may not.
<b style="color:#17924f">Green dot</b>: rail signal. <b style="color:#1f6fe0">Blue dot</b>: chain signal. <b style="color:#c0392b">Red square</b>: train stop.%s</p>'''
def one(name, s):
    S, T, ex = designs.get(name); t = html.escape(getattr(designs, 'TITLES', {}).get(name, name))
    return bp.show(T, T.B, T.where, t, s) if hasattr(T, 'B') else sp.show(S, T, t, s)
def page(out, parts_, more=''):
    open(out + '.html', 'w').write('<meta charset="utf-8"><body style="margin:0;background:#fff;width:max-content">' + KEY % more + ''.join(parts_) + '</body>')
    shoot(out)
def shoot(out):
    subprocess.run(['node', 'shot.js', out + '.html', '1'], env={**os.environ, 'NODE_PATH': subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()}, check=True)
    from PIL import Image, ImageChops
    im = Image.open(out + '.png').convert('RGB'); b = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox(); im.crop((0, 0, min(im.size[0], b[2] + 14), im.size[1])).save(out + '.png')
if __name__ == '__main__': page(sys.argv[1], [one(n, float(sys.argv[2])) for n in sys.argv[3:]])
