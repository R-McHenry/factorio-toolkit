"""the campaign against the nests: the spider's own launchers, from where no worm reaches it. A rocket flies thirty-six tiles, a small
worm spits twenty-five. (It was land mines, set by the spider's robots over the nest: ten robots and four nests in five minutes at best,
and none came home when a nest stood ten tiles from where the last run had it. Forty-four rockets take the same nest in twenty
seconds, wherever in the patch it settled, and nothing is lost)"""
# (x, y, seconds there): twenty-nine tiles off the nearest worm or spawner, a second stop for those that lie behind. A launcher fires two
# rockets in three seconds, a nest of six with its seventy biters took a hundred and eighty of them: two launchers and two and a half minutes.
# (Twenty-two seconds, as it was, with one launcher full, killed nothing at all, and the copper's guard was dead at 107m)
STOPS={'v':[(-189,19,40)],'x':[(-338,18,20),(-349,2,40)],'s':[(-453,252,150)],'n':[(87,-225,45),(90,-265,60)],'q':[(-160,-221,20),(-108,-185,5),(-70,-195,8),(-35,-200,8),(0,-195,10),(43,-193,15),(85,-195,10),(93,-262,15),(127,-212,15),(170,-200,8),(224,-238,20),(250,-195,8),(300,-200,8),(345,-200,6),(390,-225,10),(435,-215,6),(480,-232,25),(540,-180,8)],'y':[(-222,-130,25),(-335,-16,25),(-445,72,30),(-453,250,40)],'p':[(-215,-60,15),(-150,-125,30),(-60,-180,12),(20,-200,12),(90,-220,40),(170,-185,25),(235,-160,20)],'w':[(-222,-130,40),(-335,-16,60),(-445,72,40)],'e':[(462,-20,60),(471,-23,40)],'f':[(500,-158,30),(500,-167,15),(482,-222,45)]}
def camp(nests):
    return '\n'.join(q for n in nests for x,y,t in STOPS[n] for q in (f'  game --file spider.lua go {x},{y}','  when arrived kit-spider',f'  at +{t}s'))
