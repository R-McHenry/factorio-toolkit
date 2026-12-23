"""What a play was refused: its lines whose answer was a Lua error, a failed import or a "not ok", which the play's own log shows like any other line.
python lab/refused.py [RECORD]      RECORD: a play's .jsonl; the run's own if none is named"""
import collections, json, sys
path = sys.argv[1] if len(sys.argv) > 1 else r"C:\fk\.game\spine\plays\spine.jsonl"
SIGNS = ("Cannot execute command", '"ok":false', "import failed", "not pasted")
said, first = collections.Counter(), {}
for l in open(path, encoding="utf8", errors="replace"):
    try:
        r = json.loads(l)
    except ValueError:
        continue
    if r.get("row") != "action":
        continue
    c = r.get("changed") or {}
    bad = [str(x) for x in c.get("lines") or [] if any(s in str(x) for s in SIGNS)]
    bad += [f["code"] + ": " + f["msg"] for f in c.get("findings") or [] if f.get("code") in ("paste-failed", "platform-island")]
    if " board " in r.get("words", ""):              # said three times over, in case no rocket stood ready: the later ones find no spider
        bad = [b for b in bad if "no spider" not in b]
    if " launch " in r.get("words", ""):             # so does the beat that sends it up: the ship is gone with it
        bad = [b for b in bad if "is not over" not in b]
    if " drop " in r.get("words", "") or " deploy " in r.get("words", ""):      # and those that set it down, till it is there
        bad = [b for b in bad if not any(w in b for w in ("between planets", "no spidertron", "no surface"))]
    for b in bad:
        k = (r.get("line"), r.get("words", "")[:90], b[:200])
        said[k] += 1
        first.setdefault(k, r.get("started") or 0)
for k, n in said.items():
    t = first[k] // 3600
    print(f"[{k[0]}] {t // 60}h{t % 60:02d} x{n}  {k[1]}\n      {k[2]}")
print(len(said), "refused")
