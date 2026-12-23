"""A look ahead on the bench: a save of the run, with all that spine.plan pastes from its ribs' block to the silo built at once and free, and then the plan's own
lines from the silo on. It shows what the late districts lack while the run itself is still hours before them. Nothing of it goes back into the run but what was learnt.
python lab/ahead.py SAVE END      SAVE: a zip in the run's saves; END: +4h; the bench is the game folder spine-survey
python lab/ahead.py go PLANET END [LABEL]     the bench as it stands goes on with the plan's block for that planet, its rides and the research that is still open; from the line
      so labelled on, if one is named: of what is before it only the labels stay, on a word that does nothing"""
import os, re, shutil, subprocess, sys, time
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN, BENCH = r"C:\fk\.game\spine", r"C:\fk\.game\spine-survey"
FIRST, SILO, SHIPS = "( [ # the second half of the red circuits", "[ # the silo sends up", "# vulcanus {"
LEFT = ("guard", "pickets", "lasers", "mods_", "beacons")
fk = lambda *a: subprocess.run([sys.executable, "-m", "fk", *a], cwd=os.path.join(here, "lab"))
text = open(os.path.join(here, "spine.plan"), encoding="utf8").read()
local = lambda p: p.replace(" out/", " ../out/").replace(" lua/", " ../lua/")
write = lambda name, plan: open(os.path.join(here, "lab", name), "w", encoding="utf8", newline="\n").write(plan)


def build(end):
    i, j, k = text.index(FIRST), text.index(SILO), text.index(SHIPS)
    now, later = [], []
    for l in text[i:j].splitlines():
        s = re.sub(r"^[\s\[\](]*(\w+: )?", "", l.split("#")[0]).strip()
        if s.startswith("decon"):
            now.append(s.replace("decon", "remove", 1))
        elif s.startswith("paste") and not any(w in s for w in LEFT):
            now.append(s.replace(" ghosts", ""))
        elif s.startswith(("turn", "carry")):
            now.append(s)
    for l in text[j:k].splitlines()[1:]:
        if "when built heavy" not in l:
            later.append(l)
        if "when built orbit" in l:
            later.append("      research space-platform-thruster")
    plan = "from ahead\n[\n" + "\n".join("  " + s for s in now) + "\n  game --file ahead2.lua\n" + "\n".join(later) + "\n]\nend +" + end.lstrip("+") + "\n"
    return local(plan)


def onward(planet, end, save, label=None):
    """The plan of the planet's block, with the lines after the tracks that belong to it."""
    parts = re.findall(rf"^ *# {planet} {{\n(.*?)^ *# {planet} }}", text, re.M | re.S)
    if label:
        rows = parts[0].splitlines()
        at = next(i for i, l in enumerate(rows) if l.strip().startswith(label + ":"))
        kept = [(re.match(r"\s*(\w+): (paste .*)?", l), l) for l in rows[:at]]
        parts[0] = "\n".join([m[0] if m[2] else f"{m[1]}: game --file spider.lua list" for m, l in kept if m] + rows[at:]) + "\n"
    lines = [l for l in text.splitlines() if re.match(r"on (above|metal|farmed|worlds|cold|rich) ", l)]
    lines = [re.sub(r" and built \w+(?= )", "", l) for l in lines]
    return local(f"from {save}\n[\n" + parts[0] + "]\n" + "\n".join(lines) + "\n" + "".join(parts[1:]) + "end +" + end.lstrip("+") + "\n")


if __name__ == "__main__":
    B = ("--sim", "--folder", BENCH)
    if sys.argv[1] == "go":
        save = f"onward{int(time.time())}"      # a name of its own: a play goes on from the checkpoints of one that began with the same words
        write(".ahead.plan", onward(*sys.argv[2:4], save, *sys.argv[4:5]))
        fk("sim", "save", save, "--folder", BENCH); fk("sim", "stop", "--folder", BENCH)
        sys.exit(fk("sim", "play", ".ahead.plan", "--folder", BENCH).returncode)
    write(".ahead.plan", build(sys.argv[2]))
    fk("sim", "stop", "--folder", BENCH); fk("sim", "stop", "--folder", BENCH)
    save = sys.argv[1] if os.path.exists(sys.argv[1]) else os.path.join(RUN, "planner", "write", "saves", sys.argv[1])
    shutil.copy(save, os.path.join(BENCH, "planner", "write", "saves", "m_ahead.zip"))
    fk("sim", "start", "--folder", BENCH); fk("sim", "load", "m_ahead", "--folder", BENCH)
    fk("game", "--file", "ahead1.lua", *B)
    write(".save.plan", "[ save ahead ]\n")
    fk("sim", "play", ".save.plan", "--folder", BENCH)
    fk("sim", "play", ".ahead.plan", "--folder", BENCH)
