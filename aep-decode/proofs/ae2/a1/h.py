import subprocess, os, sys
import py_aep
AER = r"C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\aerender.exe"
FF = r"C:\Program Files\Derivative\TouchDesigner\bin\ffmpeg.exe"
W = os.path.dirname(os.path.abspath(__file__))
CELL = 8
def newproj():
    app = py_aep.new("26.0x67"); return app.project
def mkcomp(project, name, w=128, h=128, dur=1.0, fps=25.0):
    return project.root_folder.add_comp(name, w, h, 1.0, dur, fps)
def prop(layer, mn):
    return next(p for p in layer.transform.properties if p.match_name == mn)
def cell(comp, i, value=None, expr=None, name=None, color=(1,1,1), per_row=16):
    x = (i % per_row) * CELL + CELL / 2; y = (i // per_row) * CELL + CELL / 2
    s = comp.add_solid(list(color), name or f"c{i}", CELL, CELL, 1.0)
    prop(s, "ADBE Position").value = [x, y, 0.0]
    op = prop(s, "ADBE Opacity")
    if expr is not None: op.expression = expr
    elif value is not None: op.value = value
    return s
def render(aep, comp, frame=0, tag=None, extra=None, tmpl="H.264 - Match Render Settings - 15 Mbps", ext="mp4"):
    tag = tag or os.path.splitext(os.path.basename(aep))[0]
    out = os.path.join(W, tag + "." + ext); log = os.path.join(W, tag + ".log")
    if os.path.exists(out): os.remove(out)
    cmd = [AER, "-project", aep, "-comp", comp, "-s", str(frame), "-e", str(frame), "-OMtemplate", tmpl, "-output", out] + (extra or [])
    with open(log, "w") as f:
        subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=600)
    t = open(log, errors="replace").read()
    ok = "Finished composition" in t
    errs = [l for l in t.splitlines() if "ERROR" in l.upper() or "warning" in l.lower()]
    return ok, out, errs
def frame_gray(path, w=128, h=128):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    return r.stdout
def cells(path, n, w=128, h=128, per_row=16):
    d = frame_gray(path); out = []
    for i in range(n):
        x0 = (i % per_row) * CELL + 2; y0 = (i // per_row) * CELL + 2
        v = [d[(y0 + dy) * w + x0 + dx] for dy in range(4) for dx in range(4)]
        out.append(round(sum(v) / 16, 1))
    return out
def rgb_cells(path, pts, w=128, h=128):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    d = r.stdout; out = []
    for (x, y) in pts:
        px = [d[((y + dy) * w + x + dx) * 3: ((y + dy) * w + x + dx) * 3 + 3] for dy in range(-1,2) for dx in range(-1,2)]
        out.append(tuple(round(sum(p[c] for p in px) / 9) for c in range(3)))
    return out
def pix(path, pts, w=128, h=128):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    d = r.stdout
    return [tuple(d[(y * w + x) * 3:(y * w + x) * 3 + 3]) for (x, y) in pts]
MEDIA = os.path.join(W, "media")
QUAD = [(32, 32), (96, 32), (32, 96), (96, 96)]
def footage_comp(project, name, items, w=128, h=128, dur=1.0):
    """items: list of (FootageItem, quadrant index). returns comp, layers"""
    c = mkcomp(project, name, w, h, dur)
    ls = []
    for it, q in items:
        l = c.add(it)
        prop(l, "ADBE Position").value = [QUAD[q][0], QUAD[q][1], 0.0]
        ls.append(l)
    return c, ls
