"""the campaign against the nests: the spider's own launchers, from where no worm reaches it. A rocket flies thirty-six tiles, a small
worm spits twenty-five. (It was land mines, set by the spider's robots over the nest: ten robots and four nests in five minutes at best,
and none came home when a nest stood ten tiles from where the last run had it. Forty-four rockets take the same nest in twenty
seconds, wherever in the patch it settled, and nothing is lost)"""
# (x, y, seconds there): twenty-nine tiles off the nearest worm or spawner, a second stop for those that lie behind. A launcher fires two
# rockets in three seconds, a nest of six with its seventy biters took a hundred and eighty of them: two launchers and two and a half minutes.
# (Twenty-two seconds, as it was, with one launcher full, killed nothing at all, and the copper's guard was dead at 107m)
STOPS={'v':[(-189,19,40)],'x':[(-338,18,20),(-344,7,40)],'s':[(-453,252,150)],'n':[(87,-225,45),(90,-265,60)],'m':[(122,-140,50),(205,-165,50)],'w':[(-222,-130,40),(-335,-16,75)],'e':[(462,-20,60),(471,-23,40)],'f':[(500,-158,30),(500,-167,15)]}
def camp(nests):
    return '\n'.join(q for n in nests for x,y,t in STOPS[n] for q in (f'  game --file spider.lua go {x},{y}','  when arrived kit-spider',f'  at +{t}s'))
