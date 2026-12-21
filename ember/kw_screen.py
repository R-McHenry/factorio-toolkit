"""Staggered north screen, leaving the copper belt and electricity corridor clear."""
from spine_build import Parts
p=Parts()
for i in range(4):
    for x in range(-51+i%2,77,2):
        if not 20<=x<=30:p.put('land-mine',x,-55-2*i)
p.save('kw_screen')

# A second approach runs south from the eastern nests to the green circuit banks.
# Keep three staggered rows between the westbound ore belt and the assemblers.
p=Parts()
for i in range(3):
    for x in range(127+i%2,175,2):
        p.put('land-mine',x,2+2*i)
p.save('kw_bank_screen')
