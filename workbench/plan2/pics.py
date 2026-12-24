"""The two pictures of the README, from the checked plans."""
import glob, json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': '#191919', 'axes.labelcolor': '#666666', 'xtick.color': '#666666', 'ytick.color': '#191919', 'axes.edgecolor': '#d9d9d9'})
S = ('#257de0', '#f47230', '#00b894'); G_ = '#e6e6e6'; INK = '#191919'; SUB = '#666666'
def clean(a):
    for s in ('top', 'right', 'left'): a.spines[s].set_visible(False)
    a.tick_params(length=0)
def worth(G, out):
    """G: [(title, minutes without any of it, [(name, minutes)])]; bars are the share of the time saved."""
    fig, ax = plt.subplots(1, len(G), figsize=(11, 3.6), sharex=True); top = max(1 - v / b for _, b, r in G for _, v in r) * 121
    for a, (title, b, r) in zip(ax, G):
        y = 4 - np.arange(len(r)); s = [100 * (1 - v / b) for _, v in r]; a.barh(y, s, height=.55, color=S[0], zorder=2); a.set_yticks(y, [n for n, _ in r], fontsize=9); a.set_ylim(-.6, 4.6); a.set_xlim(0, top); clean(a); a.xaxis.grid(True, color=G_, lw=.8); a.set_axisbelow(True); a.axvline(0, color='#bbbbbb', lw=1); a.xaxis.set_major_formatter(lambda v, _: f'{v:.0f}%')
        for q, v in zip(y, s): a.text(max(v, 0) + top * .02, q, f'{v:.1f}%', va='center', fontsize=9, color=INK)
        a.set_title(title, loc='left', fontsize=10, color=INK)
    ax[1].set_xlabel('share of the time saved against none of them'); fig.suptitle('One rocket hardly needs modules or beacons; a large goal does', x=.01, ha='left', fontsize=12.5, fontweight='bold'); fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(out, dpi=170); plt.close(fig)
def story(f, out):
    g = json.load(open(f)); from audit import load
    w, P, _ = load(f); at = np.concatenate([[0], np.cumsum(g['dt']) / 60]); K = P.K; N = np.vstack([P.N, P.N[-1]]); get = lambda *n: sum((N[:, K.index(k)] for k in n if k in K), np.zeros(len(N))); mods = lambda c: sum((N[:, i] for i, k in enumerate(K) if k.startswith(c + '-module')), np.zeros(len(N)))
    rows = [('machines', [('mining drills', get('burner-mining-drill', 'electric-mining-drill')), ('furnaces', get('stone-furnace', 'steel-furnace', 'electric-furnace')), ('assemblers', get('assembling-machine-1', 'assembling-machine-2', 'assembling-machine-3'))]), ('modules', [('productivity', mods('productivity')), ('speed', mods('speed'))]), ('beacons and assembler 3', [('beacons', get('beacon')), ('assembler 3', get('assembling-machine-3'))])]
    rows = [r for r in rows if any(l[1].max() > .5 for l in r[1])]; fig, ax = plt.subplots(len(rows), 1, figsize=(9, 2 + 1.9 * len(rows)), sharex=True, gridspec_kw=dict(height_ratios=(1.5, 1, 1)[:len(rows)]))
    for a, (title, ls) in zip(ax, rows):
        clean(a); a.yaxis.grid(True, color=G_, lw=.8); a.set_axisbelow(True); a.set_title(title, loc='left', fontsize=10.5); hi = max(max(l[1].max() for l in ls), 1); ends = sorted(((l[1][-1], i) for i, l in enumerate(ls))); pos = {}; last = -1e9
        for v, i in ends: last = max(v, last + hi * (.10 if a is ax[0] else .15)); pos[i] = last
        for i, (n, v) in enumerate(ls): a.step(at, v, where='post', color=S[i], lw=2, solid_capstyle='round'); a.plot([at[-1]], [v[-1]], 'o', ms=5, color=S[i], mec='white', mew=1.2, clip_on=False); a.annotate(f'{n} {v[-1]:.0f}', (at[-1], v[-1]), xytext=(at[-1] * 1.02, pos[i]), va='center', fontsize=9, color=INK, annotation_clip=False, arrowprops=dict(arrowstyle='-', color='#bbbbbb', lw=.7) if abs(pos[i] - v[-1]) > hi * .03 else None)
        a.set_ylim(0, hi * 1.12); a.set_xlim(0, at[-1])
    last = -9e9; lab = ax[0]
    for k, n in (('logistic-science-pack', 'green science'), ('chemical-science-pack', 'blue science'), ('modules', 'modules'), ('effect-transmission', 'beacons'), ('rocket-silo', 'silo')):
        if k in g['T'] and g['T'][k] < g['n']:
            x = at[g['T'][k]]
            for a in ax: a.axvline(x, color='#c9c9c9', lw=.9, ls=(0, (3, 3)), zorder=0)
            lab.annotate(f'{n} {x:.0f}', (x, 1.0), xycoords=('data', 'axes fraction'), rotation=90, ha='right', va='top', fontsize=8, color=SUB, xytext=(-2, -2), textcoords='offset points')
    ax[-1].set_xlabel('minutes from the start'); fig.suptitle(f'The best plan found: a rocket in {at[-1]:.1f} minutes, half a second a thing', x=.01, ha='left', fontsize=13, fontweight='bold'); fig.tight_layout(rect=(0, 0, .87, .98)); fig.savefig(out, dpi=170); plt.close(fig)
if __name__ == '__main__':
    # a set with more choice can use every plan of a set with less
    got = lambda m, s: [json.load(open(f))['total'] for f in glob.glob(f'plans/*_{m}_{s}.json')]; best = lambda m, s: min(v for q in ('none', 'm', 'm3', 'mb', 'mb3') if set(q.replace('none', '')) <= set(m.replace('none', '')) for v in got(q, s)); big = lambda x: json.load(open(f'plans/n_200000_{x}.json'))['total']
    names = (('m', 'modules'), ('m3', '+ assembler 3'), ('mb', '+ beacons'), ('mb3', 'all three'))
    worth([('a rocket, half a second a thing', best('none', '0.5'), [(n, best(m, '0.5')) for m, n in names]), ('a rocket, one thing a tick', best('none', '0.0166667'), [(n, best(m, '0.0166667')) for m, n in names]), ('200,000 processing units', big('00_none'), [('modules', big('00_m')), ('+ beacons', big('00_mb')), ('all three', big('00')), ('+ quality', big('20')), ('EM plants instead', big('01'))])], 'worth.png'); story(sys.argv[1], 'story.png')
