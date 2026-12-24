"""Picture 1: what a step of quality costs against what it gives."""
import json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
Q = ('normal', 'uncommon', 'rare', 'epic', 'legendary'); IT = (('electromagnetic-plant', 'EM plant', '#257de0'), ('productivity-module-3', 'Productivity module 3', '#f47230'), ('speed-module-3', 'Speed module 3', '#00b894'), ('assembling-machine-3', 'Assembling machine 3', '#f2a600'), ('beacon', 'Beacon', '#ee7fac'))
fig, ax = plt.subplots(1, 2, figsize=(12, 5.6), sharey=True, dpi=160); fig.patch.set_facecolor('white')
for a, (st, ti) in zip(ax, (('unlock', 'Legendary just learned: normal quality-3 modules in the loops'), ('late', 'Late: legendary quality-3 modules in the loops'))):
    d = json.load(open(f'cost-{st}-10.json'))['cost']; ends = []
    for k, n, c in IT:
        y = [d[f'{k}|{q}'][0] / d[f'{k}|normal'][0] for q in Q]; a.plot(range(5), y, color=c, lw=2, marker='o', ms=7, mec='white', mew=1.5, zorder=3); ends.append([y[-1], f'{n}  ×{y[-1]:.0f}' if y[-1] >= 9.95 else f'{n}  ×{y[-1]:.1f}'])
    sp = (1, 1.3, 1.6, 1.9, 2.5); a.plot(range(5), sp, color='#666666', lw=2, ls=(0, (4, 3)), zorder=2); ends.append([2.5, 'What it gives: ×2.5\n(beacon only ×1.67)'])
    ends.sort(); import math; ys = [math.log10(e[0]) for e in ends]
    for _ in range(200):
        for i in range(len(ys) - 1):
            g = ys[i + 1] - ys[i]
            if g < .125: ys[i] -= (.125 - g) / 2; ys[i + 1] += (.125 - g) / 2
    for (v, t), y in zip(ends, ys): a.annotate(t, (4, v), xytext=(4.16, 10 ** y), textcoords='data', va='center', fontsize=9.5, color='#191919', arrowprops=dict(arrowstyle='-', color='#bbbbbb', lw=.8, shrinkA=1, shrinkB=4) if abs(math.log10(v) - y) > .01 else None, annotation_clip=False)
    a.set_yscale('log'); a.set_xticks(range(5), Q); a.set_xlim(-.2, 6.2); a.set_ylim(.8, 600); a.set_yticks([1, 3, 10, 30, 100, 300], ['×1', '×3', '×10', '×30', '×100', '×300']); a.minorticks_off(); a.grid(axis='y', color='#e8e8e8', lw=.8); a.set_axisbelow(True)
    for s in ('top', 'right', 'left'): a.spines[s].set_visible(False)
    a.spines['bottom'].set_color('#bbbbbb'); a.tick_params(length=0, colors='#666666', labelsize=9.5); a.set_title(ti, loc='left', fontsize=10.5, color='#191919')
fig.suptitle('Raising an EM plant costs far more than raising a module or an assembler', x=.012, y=.975, ha='left', fontsize=14, color='#191919', weight='bold'); fig.text(.012, .895, 'Price of one item against a normal one, cheapest way found by linear program over all recipes and recycling (raw items plus machine time and energy)', fontsize=9.5, color='#666666')
fig.tight_layout(rect=(0, 0, 1, .9)); fig.savefig('cost.png')
