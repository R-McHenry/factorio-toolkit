"""The two pictures of the README, from the checked plans."""
import json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': '#191919', 'axes.labelcolor': '#666666', 'xtick.color': '#666666', 'ytick.color': '#191919', 'axes.edgecolor': '#d9d9d9'})
S = ('#257de0', '#f47230', '#00b894'); G = '#e6e6e6'; INK = '#191919'; SUB = '#666666'
def clean(a):
    for s in ('top', 'right', 'left'): a.spines[s].set_visible(False)
    a.tick_params(length=0)
def worth(V, out):
    """V: {act: {mode: minutes}}; bars are minutes saved against no modules, beacons or assembler 3."""
    names = [('m', 'modules'), ('m3', 'modules, assembler 3'), ('mb', 'modules, beacons'), ('mb3', 'all three')]; fig, ax = plt.subplots(1, 2, figsize=(10, 3.1), sharex=True); top = max(v['none'] - v[m] for v in V.values() for m, _ in names ) * 1.15
    for a, (act, title) in zip(ax, ((.5, 'half a second a thing'), (1 / 60, 'one thing a tick'))):
        v = next(x for k, x in V.items() if abs(k - act) < 1e-3); y = np.arange(4)[::-1]; s = [v['none'] - v[m] for m, _ in names]; a.barh(y, s, height=.55, color=S[0], zorder=2); a.set_yticks(y, [n for _, n in names]); a.set_xlim(0, top); clean(a); a.xaxis.grid(True, color=G, lw=.8, zorder=0); a.set_axisbelow(True); a.axvline(0, color='#bbbbbb', lw=1)
        for i, (m, _) in enumerate(names): a.text(max(s[i], 0) + top * .015, y[i], f'{s[i]:.1f}', va='center', fontsize=9, color=INK)
        a.set_title(f'{title}: {v["none"]:.1f} min without', loc='left', fontsize=10.5, color=INK); a.set_xlabel('minutes saved')
    ax[1].set_yticklabels([]); fig.suptitle('A rocket from a bare start: what each choice saves', x=.01, ha='left', fontsize=13, fontweight='bold'); fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(out, dpi=170); plt.close(fig)
def story(f, out):
    g = json.load(open(f)); from audit import load
    w, P, _ = load(f); at = np.concatenate([[0], np.cumsum(g['dt']) / 60]); K = P.K; N = np.vstack([P.N, P.N[-1]]); get = lambda *n: sum(N[:, K.index(k)] for k in n if k in K); mods = lambda c: sum((N[:, i] for i, k in enumerate(K) if k.startswith(c + '-module')), np.zeros(len(N)))
    rows = [('machines', [('mining drills', get('burner-mining-drill', 'electric-mining-drill')), ('furnaces', get('stone-furnace', 'steel-furnace', 'electric-furnace')), ('assemblers', get('assembling-machine-1', 'assembling-machine-2', 'assembling-machine-3'))]), ('modules', [('productivity', mods('productivity')), ('speed', mods('speed'))]), ('beacons and assembler 3', [('beacons', get('beacon')), ('assembler 3', get('assembling-machine-3'))])]
    fig, ax = plt.subplots(3, 1, figsize=(9, 7.6), sharex=True, gridspec_kw=dict(height_ratios=(1.5, 1, 1)))
    for a, (title, ls) in zip(ax, rows):
        clean(a); a.yaxis.grid(True, color=G, lw=.8); a.set_axisbelow(True); a.set_title(title, loc='left', fontsize=10.5); hi = max(max(l[1].max() for l in ls), 1); ends = sorted(((l[1][-1], i) for i, l in enumerate(ls))); pos = {}; last = -1e9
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
    V = {}
    for a, s in ((.5, '0.5'), (1 / 60, '0.0166667')): V[a] = {m: json.load(open(f'v_{m}_{s}.json'))['total'] for m in ('none', 'm', 'mb', 'm3', 'mb3')}
    worth(V, 'worth.png'); story(sys.argv[1], 'story.png')
