"""The networks of the table by name: get(name) -> (scene, track, extras). Plans come from results/plans.json and results/roughplans.json."""
import bench, blocks, blockplan as bp, evens, roughplans, autosignal
W = (1., 3., .25, .24)                                               # the weights chosen in the game (pickb.py)
BLOCKS = {'blocks12s1': (1, 0, False), 'blocks12s2': (1, 0, False), 'blocks24s1': (2, 2, False), 'blocks24s2': (2, 2, False), 'blocks48s1': (2, 2, True), 'blocks48s2': (2, 2, True)}      # lines, tail, four tracks upright
TITLES = {'even48 h48 wide': 'Forty-eight stations: clusters on one track, four tracks in the big H between them', 'even12 h12': 'Twelve stations on an even grid: two clusters on one track, one waiting zone between', 'rough24s1': 'Twenty-four rough sites and three lakes: the tree finds its own lines (dashes lead from a site to its stop)',
          'blocks24s1': 'Twenty-four factory blocks packed along two lines (blue A, red B; the dark ones are three times as busy)', 'even48 h48 fat, two lane changes': 'Forty-eight stations: clusters on one track, two tracks between, four in the middle',
          'blocks48s1': 'Forty-eight factory blocks; the upright trunk has four tracks'}
ROUGH = {'rough12s1': '1', 'rough12s2': '1', 'rough24s1': '2', 'rough24s2': '2', 'rough48s1': '3', 'rough48s2': '3'}
def get(name):
    """'even24 line24', 'blocks12s1', 'blocks12s1 1:2:0', 'rough24s1 2'"""
    sc, *how = name.split(' ', 1)
    if sc.startswith('even'):
        S, T = evens.make(how[0]); ex = {}
    elif sc.startswith('blocks'):
        n, sd = map(int, sc[6:].split('s')); B = blocks.blocks(n, sd); lines, tail, fat = map(int, how[0].split(':')) if how else BLOCKS[sc]
        P, T, where = bp.build(B, lines, tail, W, fat); S = B.scene; ex = blocks.fits(B, where, T); T.where, T.B = where, B
    else:
        n, sd = map(int, sc[5:].split('s')); S = bench.scene(n, True, sd); o = how[0] if how else ROUGH[sc]; o, _, tail = o.partition(':')
        P = roughplans.load(f"{sc} {o.replace('p', 'f')}", S); P.fat = 2 if 'p' in o else P.fat; T = autosignal.fitted(lambda more: P.rails(int(tail or 0), more)); ex = {}
    f = autosignal.verify(T); assert not f, (name, f)
    if not sc.startswith('blocks'): bench.check(S, T)
    return S, T, ex
