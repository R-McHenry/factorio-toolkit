"""Where a farm tower stands best: python lab/farmsite.py y|j X0 Y0 X1 Y1 [N] over lab/gleba-tiles.txt (lua/farm.lua at step 1).
A plot is a whole 3x3 of soil (Y, J) or of the wetland that takes made soil (y, j); the tower's body wants dry ground."""
import sys
rows, X = {}, -130
for l in open(__file__.replace("farmsite.py", "gleba-tiles.txt")):
    p = l.split()
    if len(p) == 2 and p[0].lstrip("-").isdigit():
        rows[int(p[0])] = p[1]
at = lambda x, y: rows.get(y, "")[x - X:x - X + 1] or " "
kind, box, n = sys.argv[1], [int(v) for v in sys.argv[2:6]], int((sys.argv[6:] or ["8"])[0])
best = []
for x in range(box[0], box[2] + 1):
    for y in range(box[1], box[3] + 1):
        body = [at(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        fill = sum(c in "wyjYJ" for c in body)
        if any(c in "~#" for c in body):
            continue
        plots, soil = 0, 0
        for i in range(-3, 4):
            for j in range(-3, 4):
                p = [at(x + 3 * i + a, y + 3 * j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
                if (i or j) and all(c in kind + kind.upper() for c in p):
                    plots += 1
                    soil += sum(c == kind for c in p)
        best.append((plots, -soil, -fill, x, y))
for f in (0, 9):
    print("no landfill" if not f else "on landfill")
    for p, s, w, x, y in sorted((b for b in best if -b[2] <= f), reverse=True)[:n]:
        print(f"  tower {x},{y}: {p} plots, {-s} soil to make, {-w} landfill")
    natural = sorted((b for b in best if -b[2] <= f and b[1] > -20), reverse=True)[:n]
    print("  natural:", "; ".join(f"{x},{y}: {p} plots {-s} soil" for p, s, w, x, y in natural))
