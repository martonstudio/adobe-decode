#!/usr/bin/env python3
"""Build aep-decode/coverage.md from the area files.

    python3 tools/build_docs.py

The area files (areas/<area>.md) are the source. Each has a "## Functions" table
(| function | object | py_aep route | status | proof |) and a "## Not done" list. This script only arranges them:
- coverage.md: every area's Functions table and Not done list, a count of rows per status,
  and the functions of areas/_checklist.json that no table names.
Edit the area files, then run this again. Do not edit coverage.md by hand.
"""
import json, os, re, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLES = collections.OrderedDict([
    ("a1_project_items", "Project, items, sources, import options"),
    ("a2_comps_layers", "Comps and layers"),
    ("a3_properties_keyframes", "Properties, keyframes, expressions, effects by match name"),
    ("a4_masks_text_markers", "Masks, text, markers"),
    ("a5_render_queue", "Render queue and output modules"),
])
STATUS = [  # first match wins, on the lower-cased status cell
    ("not possible", "not possible"), ("changes nothing", "changes nothing"),
    ("not done", "not done"), ("not run", "not done"), ("not tested", "not done"),
    ("not captured", "not done"), ("not called", "not done"),
    ("unverified", "unverified"), ("structure", "unverified"), ("captured", "unverified"),
    ("written", "unverified"), ("survives", "unverified"),
    ("render", "render"), ("readback", "readback"),
]
ORDER = ["render", "readback", "unverified", "not possible", "changes nothing", "not done", "other"]


def sections(text):
    """[(heading, body)] split on '## ' headings; text before the first heading has heading ''."""
    out, head, buf = [], "", []
    for line in text.split("\n"):
        if line.startswith("## "):
            out.append((head, "\n".join(buf).strip("\n")))
            head, buf = line[3:].strip(), []
        elif line.startswith("# ") and not out and not buf:
            continue                              # the area file's own title
        else:
            buf.append(line)
    out.append((head, "\n".join(buf).strip("\n")))
    return [(h, b) for h, b in out if h or b.strip()]


def cells_of(row):
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]   # "\|" is a pipe inside a cell


def status_of(row):
    cells = cells_of(row)
    if len(cells) < 5:
        return "other"
    s = cells[3].lower()
    lead = re.match(r"(render|readback)\b", s)
    if lead and "unverified" not in s and "not opened" not in s and "not captured" not in s:
        return lead.group(1)              # "written" in a proof note does not make it unverified
    for key, name in STATUS:
        if key in s:
            return name
    return "other"


def main():
    check = json.load(open(os.path.join(HERE, "areas", "_checklist.json")))["areas"]
    cov, summary, missing = [], [], {}
    for area, title in TITLES.items():
        path = os.path.join(HERE, "areas", area + ".md")
        if not os.path.exists(path):
            continue
        secs = sections(open(path, encoding="utf-8").read())
        cov.append(f"## {title}\n\nSource: `areas/{area}.md`.\n")
        counts, named = collections.Counter(), set()
        for head, body in secs:
            low = head.lower()
            if low.startswith("functions"):
                rows = [l for l in body.split("\n") if l.startswith("|") and not re.match(r"^\|\s*-", l)][1:]
                for r in rows:
                    counts[status_of(r)] += 1
                    named.add(cells_of(r)[0])
                cov.append(body + "\n")
            elif low.startswith("not done"):
                cov.append("### Not done\n\n" + body + "\n")
        summary.append((title, counts))
        missing[area] = [n for n in check.get(area, []) if n not in named]
    head = ["# After Effects functions: what can be done by editing the .aep",
            "",
            "Built by `tools/build_docs.py` from the area files; do not edit by hand.",
            "The function list is the writable attributes and the methods of the After Effects scripting objects for the "
            "project, items, sources, layers, properties, keyframes, effects, masks, text, markers, import options and the "
            "render queue (After Effects Scripting Guide, `areas/_checklist.json`). The route is `py_aep` 0.20.0. "
            "No After Effects was run to make this table: each status comes from what `after-effects.md` and `AGENTS.md` record.",
            "",
            "Status words, as each area used them:",
            "- render: a file written by the route was rendered by `aerender` (After Effects opened it) and the result was checked.",
            "- readback: After Effects opened a file written by the route and reported the value.",
            "- unverified: `py_aep` can write it, but no run is recorded, or only a `py_aep` re-parse.",
            "- not possible: the value does not live in the .aep (application state, UI state, a runtime action), or After Effects itself must do it; the row says why.",
            "- changes nothing: a method that only reads or acts at runtime and does not change the saved file.",
            "- not done: `py_aep` has no way to write it.",
            "",
            "## Rows per status",
            "",
            "| area | " + " | ".join(ORDER) + " |",
            "|---|" + "---|" * len(ORDER)]
    for title, c in summary:
        head.append(f"| {title} | " + " | ".join(str(c.get(k, 0)) for k in ORDER) + " |")
    head.append("")
    tail = ["## Functions of the list that no area table names", ""]
    for area, names in missing.items():
        tail.append(f"- {TITLES[area]}: " + (", ".join(f"`{n}`" for n in names) if names else "none"))
    tail.append("")
    open(os.path.join(HERE, "coverage.md"), "w", encoding="utf-8", newline="\n").write("\n".join(head) + "\n" + "\n".join(cov) + "\n" + "\n".join(tail))
    for title, c in summary:
        print(f"{title}: " + ", ".join(f"{k} {c[k]}" for k in ORDER if c.get(k)))
    print("not named in any table:", {a: len(n) for a, n in missing.items()})


if __name__ == "__main__":
    main()
