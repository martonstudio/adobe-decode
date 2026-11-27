import subprocess, os, sys
import py_aep
AER = r"C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\aerender.exe"
FF = r"C:\Program Files\Derivative\TouchDesigner\bin\ffmpeg.exe"
FP = r"C:\Program Files\Derivative\TouchDesigner\bin\ffprobe.exe"
W = os.path.dirname(os.path.abspath(__file__))
def newproj():
    a = py_aep.new("26.0x67"); return a, a.project
def prop(layer, mn):
    return next(p for p in layer.transform.properties if p.match_name == mn)
def opacity(layer): return prop(layer, "ADBE Opacity")
def render(proj, comp, out, s=None, e=None, template="Best Settings", omt="H.264 - Match Render Settings - 15 Mbps", extra=()):
    log = out + ".log"
    if os.path.exists(out): os.remove(out)
    cmd = [AER, "-project", proj, "-comp", comp, "-OMtemplate", omt, "-output", out]
    if template: cmd += ["-RStemplate", template]
    if s is not None: cmd += ["-s", str(s), "-e", str(e)]
    cmd += list(extra)
    with open(log, "w") as f:
        subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=540)
    t = open(log, errors="ignore").read()
    ok = "Finished composition" in t
    errs = [l for l in t.splitlines() if "ERROR" in l or "rror" in l]
    return ok, errs[:5]
def gray(mp4, w, h, frame=0):
    r = subprocess.run([FF, "-v", "error", "-i", mp4, "-vf", "select=eq(n\\,%d)" % frame, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    d = r.stdout
    assert len(d) == w*h, (len(d), w*h, r.stderr[:200])
    return d
def px(d, w, x, y): return d[y*w+x]
def cell_mean(d, w, cx, cy, cs, inset=None):
    inset = cs//4 if inset is None else inset
    v = [d[y*w+x] for y in range(cy*cs+inset, (cy+1)*cs-inset) for x in range(cx*cs+inset, (cx+1)*cs-inset)]
    return sum(v)/len(v)
