#!/usr/bin/env python3
"""Build premiere-decode/coverage.md and premiere-decode/file_format.md from the area files.

    python3 tools/build_docs.py

The area files (areas/<area>.md) are the source: each was written from experiments on Premiere
(see its own text for what was verified). This script only arranges them:
- coverage.md: every area's "Functions" table and "Not done" list, a count of rows per status,
  and the functions of areas/_checklist.json that no table mentions.
- file_format.md: every area's other sections (objects and fields, rules and traps, and
  whatever else the area documents).
Edit the area files, then run this again. Do not edit the two outputs by hand.
"""
import json, os, re, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLES = collections.OrderedDict([
    ("c1_ingest", "Project panel: import, bins, interpretation, proxies"),
    ("c2a_sequences_tracks", "Sequences and tracks"),
    ("c2b_cut_editing", "Cut editing: clips on the timeline"),
    ("c9_video_effects", "Video effects, keyframes, transitions"),
    ("c5_audio", "Audio: effects from a template, transitions, mute, ducking"),
    ("c7_graphics_captions", "Graphics, titles, captions"),
    ("c8_markers_metadata", "Markers, colour labels, metadata"),
    ("c6_export", "Export, presets, Media Encoder"),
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


def status_of(row):
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]   # "\|" is a pipe inside a cell
    if len(cells) < 5:
        return "other"
    s = cells[4].lower()
    lead = re.match(r"(render|readback)\b", s)
    if lead and "unverified" not in s and "not opened" not in s and "not captured" not in s:
        return lead.group(1)              # "written" in a proof note does not make it unverified
    for key, name in STATUS:
        if key in s:
            return name
    return "other"


def main():
    check = json.load(open(os.path.join(HERE, "areas", "_checklist.json")))["areas"]
    cov, fmt, summary, missing = [], [], [], {}
    for area, title in TITLES.items():
        path = os.path.join(HERE, "areas", area + ".md")
        if not os.path.exists(path):
            continue
        secs = sections(open(path).read())
        cov.append(f"## {title}\n\nSource: `areas/{area}.md`. Tool: `tools/{area}.py`.\n")
        fmt.append(f"# {title}\n\nSource: `areas/{area}.md`.\n")
        counts, ftext = collections.Counter(), ""
        for head, body in secs:
            low = head.lower()
            if low.startswith("functions"):
                ftext = body
                rows = [l for l in body.split("\n") if l.startswith("|") and not re.match(r"^\|\s*-", l)][1:]
                for r in rows:
                    counts[status_of(r)] += 1
                cov.append(body + "\n")
            elif low.startswith("not done"):
                cov.append("### Not done\n\n" + body + "\n")
            elif head:
                fmt.append(f"## {head}\n\n{body}\n")
            elif body.strip():
                fmt.append(body + "\n")
        summary.append((title, counts))
        names = check.get(area, {})
        missing[area] = [n for n in names if n not in ftext]
    head = ["# Premiere Pro functions: what can be done by editing the .prproj",
            "",
            "Built by `tools/build_docs.py` from the area files; do not edit by hand.",
            "Premiere Pro 26.5.3, Windows 10, 26 and 27 November 2026. The function list is the write tools of "
            "premiere-pro-mcp 1.31.0 (`areas/_checklist.json`), used here only to make Premiere do each thing once so the "
            "saved file could be compared.",
            "",
            "Status words, as each area used them:",
            "- render: a file written by the tool was exported by Premiere or Media Encoder and the picture or sound was measured.",
            "- readback: Premiere opened a file written by the tool and reported the value.",
            "- unverified: written by the tool, or matched object by object against Premiere's own file, but not opened in Premiere.",
            "- not possible: no way was found; the row says why.",
            "- changes nothing: the function does not change the project file.",
            "- not done: not reached.",
            "",
            "## Rows per status",
            "",
            "| area | " + " | ".join(ORDER) + " |",
            "|---|" + "---|" * len(ORDER)]
    for title, c in summary:
        head.append(f"| {title} | " + " | ".join(str(c.get(k, 0)) for k in ORDER) + " |")
    head.append("")
    lead = os.path.join(HERE, "areas", "_lead_check.md")
    if os.path.exists(lead):
        head += [open(lead).read().rstrip("\n"), ""]
    tail = ["## Functions of the list that no area table names", ""]
    for area, names in missing.items():
        tail.append(f"- {TITLES[area]}: " + (", ".join(f"`{n}`" for n in names) if names else "none"))
    tail += ["", "Status of each: not done, unless an area row covers it under another name.", "",
             "## Multicam", "",
             "Not mapped. The server has no function that creates a multicam source sequence, so there was nothing to capture. "
             "It needs one Premiere-made project with a multicam sequence and a few angle switches to compare.", "",
             "## Functions that are not project edits", "",
             "These tools of the server do not change the project file, or only drive the interface (undo, selection, playback, "
             "analysis, planning, verification, opening and saving). They need no file operation:", "",
             ", ".join(f"`{n}`" for n in check.get("x_not_a_project_edit", {})), ""]
    open(os.path.join(HERE, "coverage.md"), "w").write("\n".join(head) + "\n" + "\n".join(cov) + "\n" + "\n".join(tail))
    intro = ["# The .prproj file format, by area",
             "",
             "Built by `tools/build_docs.py` from the area files; do not edit by hand.",
             "What each object class and field means, which action writes it, and what made Premiere refuse or ignore a file. "
             "From Premiere Pro 26.5.3 on Windows 10 unless a section says otherwise. The envelope (gzip XML, object ids and "
             "references, ticks) and the audio effect blobs are in `../premiere.md` and `AGENTS.md`. Which function has a "
             "working file operation: `coverage.md`.",
             ""]
    open(os.path.join(HERE, "file_format.md"), "w").write("\n".join(intro) + "\n" + "\n".join(fmt))
    for title, c in summary:
        print(f"{title}: " + ", ".join(f"{k} {c[k]}" for k in ORDER if c.get(k)))
    print("not named in any table:", {a: len(n) for a, n in missing.items()})


if __name__ == "__main__":
    main()
