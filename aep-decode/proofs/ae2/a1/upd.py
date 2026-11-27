import sys, re, json
AREA = r"C:\adobe_decode\repo\aep-decode\areas\a1_project_items.md"
def update(d):
    lines = open(AREA, encoding="utf-8").read().split("\n")
    seen = set()
    for i, l in enumerate(lines):
        if l.startswith("| ") and not l.startswith("| function") and not l.startswith("|---"):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            # careful: proof may not contain pipes
            if cells[0] in d:
                v = d[cells[0]]
                st, pr = v[0], v[1]
                if len(v) > 2: cells[2] = v[2]
                cells[3] = st; cells[4] = pr
                lines[i] = "| " + " | ".join(cells) + " |"; seen.add(cells[0])
    open(AREA, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    missing = set(d) - seen
    if missing: print("NOT FOUND", missing)
