import json, sys
import author, bake
for src, dst, ks in (('green.json', 'greenb.json', ('M_angels_ore6_crushed_processing_1', 'M_angels_ore5_crushed_processing_1')), ('rivals.json', 'rivalsb.json', ('M_angels_ore1_crushed_processing_2', 'M_angels_ore3_crushed_processing_1'))):
    L = json.load(open(src)); B = json.load(open(dst)); want = [(L[k]['recipe'], L[k]['n']) for k in ks if k in L]
    for k in ks: L.pop(k, None); B.pop(k, None)
    if __name__ == '__main__': json.dump(L, open(src, 'w'), indent=1); json.dump(B, open(dst, 'w'), indent=1); author.library(want, src, show=True); print(len(bake.bake_all(src, dst)), 'baked')
