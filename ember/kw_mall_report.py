"""Plot construction output by game time from two Ember planner records."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ITEMS = [
    ('assembling-machine-2', 'Tier 2 assemblers'),
    ('transport-belt', 'Transport belts'),
    ('underground-belt', 'Underground belts'),
    ('splitter', 'Splitters'),
]
START = 90
TICKS = 3600


def totals(name):
    record = Path('../.game/ember/plays', name + '.jsonl')
    values = {}
    with record.open() as f:
        for line in f:
            if '"interval"' not in line:
                continue
            row = json.loads(line)
            if row['row'] != 'interval' or row['tick'] % TICKS:
                continue
            minute = row['tick'] // TICKS
            counts = {item: row['made'].get(item, 0) for item, _ in ITEMS}
            if minute == START:
                origin = counts
            if minute >= START:
                values[minute] = {k: v - origin[k] for k, v in counts.items()}
    assert values[START] == {k: 0 for k, _ in ITEMS}
    return values


def game_time(m):
    return f'{m//60}h{m%60:02}m'


def report(previous, current, end=None):
    old, new = totals(previous), totals(current)
    end = end or min(max(old), max(new))
    times = list(range(START, end+1))
    assert end > START and all(m in old and m in new for m in times)
    sheet = Image.new('RGB', (1500, 1070), '#0c1520')
    d = ImageDraw.Draw(sheet)
    pale, secondary, now, before = '#eef5fb', '#a0b4c9', '#5bdfbe', '#e6b677'

    def text(x, y, s, size=20, col=pale, bold=False, anchor='lt'):
        font = ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf', size)
        d.text((x,y), str(s), font=font, fill=col, anchor=anchor)

    text(50,38,'Kilnway   /   Early mall production',42,bold=True)
    text(1450,48,game_time(START)+'   –   '+game_time(end),28,secondary,True,'rt')
    text(51,106,'Items made since steady50_ninety, measured once per game minute.',22,secondary)
    for x,c,name in [(930,now,current),(1200,before,previous)]:
        d.line((x,115,x+34,115),c,width=5)
        text(x+46,104,name,21,c,True)

    for index,(item,name) in enumerate(ITEMS):
        x,y = 50+(index%2)*710, 162+(index//2)*351
        d.rounded_rectangle((x,y,x+690,y+332),16,fill='#142432')
        text(x+25,y+23,name,26,pale,True)
        actual,prior = new[end][item], old[end][item]
        text(x+664,y+21,f'{actual:,}',32,now,True,'rt')
        text(x+664,y+67,f'previously {prior:,}',19,before,False,'rt')
        change = actual-prior
        text(x+25,y+67,f'{change:+,} by {game_time(end)}',20,secondary)
        maximum = max(actual,prior,1)
        def X(m): return x+75+round(565*(m-START)/(end-START))
        def Y(n): return y+271-round(153*n/maximum)
        for value in sorted({0,maximum//2,maximum}):
            yy = Y(value)
            d.line((X(START),yy,X(end),yy),'#2c4353',width=2)
            text(x+62,yy,f'{value:,}',16,secondary,False,'rm')
        for m in sorted({START+round((end-START)*f/4) for f in range(5)}):
            text(X(m),y+293,game_time(m),17,secondary,False,'mt')
        for table,colour in [(old,before),(new,now)]:
            line = [(X(m),Y(table[m][item])) for m in times]
            d.line(line,fill=colour,width=4,joint='curve')
            ex,ey=line[-1]
            d.ellipse((ex-5,ey-5,ex+5,ey+5),fill=colour)
        print(item,prior,actual,change)
    text(51,874,'First minute at each milestone',23,pale,True)
    text(1450,878,'Earlier run measured through '+game_time(max(old)),19,secondary,False,'rt')
    milestones=[(30,'AM2s'),(2000,'belts'),(180,'underground ends'),(30,'splitters')]
    for i,((item,_),(target,title)) in enumerate(zip(ITEMS,milestones)):
        x=50+355*i
        def first(series,limit):
            return next((m for m in sorted(series) if m<=limit and series[m][item]>=target),None)
        early,late=first(new,end),first(old,max(old))
        text(x,924,f'{target:,} {title}',19,pale,True)
        text(x,957,game_time(early) if early else 'Pending',24,now,True)
        text(x+108,960,'vs',19,secondary)
        text(x+153,957,game_time(late) if late else 'Pending',24,before,True)
        print(item,target,early,late)
    text(51,1018,'Both runs start at 1h30m. Counts include installed items. Each underground belt endpoint counts as one item.',19,secondary)
    sheet.save('Kilnway-mall-output.png')


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('record')
    args.add_argument('--baseline',default='kw_tap187')
    args.add_argument('--end',type=int)
    opt = args.parse_args()
    report(opt.baseline,opt.record,opt.end)
