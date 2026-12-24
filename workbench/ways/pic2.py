"""Picture 2: the best quality of EM plant, by the price of energy and the hours it will run."""
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, numpy as np
from matplotlib.colors import ListedColormap
from study import load, cost, QS
H = np.exp(np.linspace(np.log(1), np.log(1000), 90)); E = np.exp(np.linspace(np.log(3e-4), np.log(1), 100)); C = ['#84b9f3', '#519ced', '#257de0', '#1757ac', '#0e2f63']
import matplotlib.patheffects as pe; from matplotlib.patches import Patch
ink = '#191919'; halo = [pe.Stroke(linewidth=3.4, foreground='white', alpha=.85), pe.Normal()]
fig, axs = plt.subplots(2, 2, figsize=(12, 9.4), sharex=True, sharey=True, dpi=160); fig.patch.set_facecolor('white')
for row, (m, r, t) in zip(axs, (('electromagnetic-plant', 'processing-unit', 'EM plant, processing units'), ('foundry', 'casting-low-density-structure', 'Foundry, low density structures'))):
    for a, (st, s) in zip(row, (('unlock', 'legendary just learned'), ('late', 'late, legendary quality-3 modules'))):
        P, pr = load(st); Z = np.array([[min(range(5), key=lambda i: cost(P, pr, m, r, QS[i], h, energy=e * 1e-6)) for h in H] for e in E]); a.pcolormesh(H, E, Z, cmap=ListedColormap(C), vmin=-.5, vmax=4.5, shading='nearest', rasterized=True)
        a.axhline(.25, color=ink, lw=1.3, ls=(0, (4, 3)), path_effects=halo); a.text(1.1, .265, 'coal', fontsize=9, color='#191919' , bbox=dict(fc='white', ec='none', pad=1.2, alpha=.95)); s0 = pr['sun'] / 3600 * 1e6 / H; a.plot(H, s0, color=ink, lw=1.3, path_effects=halo); k = 28; a.text(H[k], s0[k], 'sun', fontsize=9, color='#191919', ha='center', va='center', bbox=dict(fc='white', ec='none', pad=1.2, alpha=.85))
        a.set_xscale('log'); a.set_yscale('log'); a.set_ylim(E[0], E[-1]); a.set_xlim(1, 1000); a.set_xticks([1, 10, 100, 1000], ['1 h', '10 h', '100 h', '1000 h']); a.set_yticks([.001, .01, .1, 1], ['0.001', '0.01', '0.1', '1']); a.minorticks_off(); a.tick_params(length=0, colors='#666666', labelsize=9.5); [v.set_visible(False) for v in a.spines.values()]; a.set_title(f'{t}: {s}', loc='left', fontsize=10.5, color='#191919')
for a in axs[1]: a.set_xlabel('hours it will run', color='#666666', fontsize=9.5)
for a in axs[:, 0]: a.set_ylabel('price of energy, raw items a MJ', color='#666666', fontsize=9.5)
fig.suptitle('On cheap power a rare EM plant is best; a legendary foundry is almost always worth it', x=.012, y=.99, ha='left', fontsize=14, color='#191919', weight='bold'); fig.text(.012, .943, 'Quality of machine with the cheapest product, with modules, beacons and layout chosen afresh for each. Dashed: coal burned in boilers. Solid: solar panels written off over the same hours.', fontsize=9.5, color='#666666')
fig.legend(handles=[Patch(fc=c, label=q) for c, q in zip(C, QS)], loc='upper left', bbox_to_anchor=(.006, .93), ncol=5, frameon=False, fontsize=10, handlelength=1.3, handleheight=1.1, columnspacing=1.8, title=None); fig.tight_layout(rect=(0, 0, 1, .9)); fig.savefig('best.png')
