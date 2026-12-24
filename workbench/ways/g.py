"""The game, asked in Lua."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ENV = dict(os.environ, PYTHONPATH='/home/user/work/fk-next', FK_FACTORIO='/home/user/factorio-2.1.28/factorio/bin/x64/factorio')
def lua(t, n='q'):
    p = os.path.join(HERE, f'.{n}.lua'); open(p, 'w').write(t); r = subprocess.run(['python3.12', '-m', 'fk', 'game', '--file', p, '--sim', '--folder', os.path.join(HERE, 'gamefolder')], capture_output=True, text=True, timeout=110, env=ENV)
    if r.returncode or 'rror' in r.stdout[:200]: raise RuntimeError((r.stdout + r.stderr)[-1500:])
    return r.stdout.strip()
def play(t):
    p = os.path.join(HERE, '.end.plan'); open(p, 'w').write(f'end +{t}\n'); r = subprocess.run(['python3.12', '-m', 'fk', 'sim', 'play', p, '--fresh', '--record', 'k', '--folder', os.path.join(HERE, 'gamefolder')], capture_output=True, text=True, timeout=300, env=ENV)
    if r.returncode: raise RuntimeError((r.stdout + r.stderr)[-800:])
