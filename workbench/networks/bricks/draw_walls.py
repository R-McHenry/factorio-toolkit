"""walls.png: an even, a blocks and a rough network; blocks.png: 48 factory blocks."""
import designs, pic, bench, sys
def one(n, title, wide, left=0):
    S, T, x = designs.get(n); kw = dict(S=S, where=getattr(T, 'where', None), field=getattr(T, 'field', None), left=left); return pic.picture(T, s=pic.fit(T, wide, **kw), title=title, **kw)
if __name__ == '__main__':
    pic.save('walls', one('b24s2 c3 w9', '24 factory blocks in three courses, the inner side roads open. Dark blocks are three times as busy', 1180), one('G24 t2', 'The even scene of 24: a course for every row, every side road open', 1000, 22), one('R24s1 c3 w2', 'A rough scene of 24: sites anywhere, three lakes', 1180, 14))
    pic.save('blocks', one('b48s1 c4 w9', '48 factory blocks in four courses, every inner side road open both ways', 1180), one('b48s1 c2', 'The same blocks in two courses: nothing can lock', 1180))
