import subprocess, os, sys, re
import py_aep
W = r"C:\adobe_decode\run\ae2\a4"
AER = r"C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\aerender.exe"
FF = r"C:\Program Files\Derivative\TouchDesigner\bin\ffmpeg.exe"

def prop(layer, mn):
    return next(p for p in layer.transform.properties if p.match_name == mn)

def render(aep, comp, tag, s=0, e=0):
    out = os.path.join(W, tag + ".mp4")
    log = os.path.join(W, tag + ".log")
    if os.path.exists(out): os.remove(out)
    r = subprocess.run([AER, "-project", aep, "-comp", comp, "-s", str(s), "-e", str(e), "-OMtemplate",
        "H.264 - Match Render Settings - 15 Mbps", "-output", out], stdout=open(log, "w"), stderr=subprocess.STDOUT, timeout=600)
    t = open(log, errors="ignore").read()
    ok = "Finished composition" in t and "aerender ERROR" not in t and "unexpected error" not in t
    if not ok: print("RENDER FAIL", tag, t[-600:])
    return out if ok else None

def frame(mp4, w, h, t=0.0):
    p = subprocess.run([FF, "-v", "error", "-ss", str(t), "-i", mp4, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    d = p.stdout
    assert len(d) == w * h * 3, (len(d), w, h, p.stderr[-300:])
    return d

def png(mp4, name, t=0.0):
    subprocess.run([FF, "-v", "error", "-y", "-ss", str(t), "-i", mp4, "-frames:v", "1", os.path.join(W, name)], capture_output=True)

def cell(d, w, x0, y0, cw, ch, thr=60):
    """returns (sum luminance, bbox of pixels > thr, mean rgb of bright pixels)"""
    tot = 0; xs = []; ys = []; rs = gs = bs = n = 0
    for y in range(y0, y0 + ch):
        base = (y * w + x0) * 3
        for x in range(cw):
            r, g, b = d[base + x*3], d[base + x*3 + 1], d[base + x*3 + 2]
            l = (r + g + b) // 3
            tot += l
            if l > thr:
                xs.append(x); ys.append(y - y0); rs += r; gs += g; bs += b; n += 1
    bb = (min(xs), min(ys), max(xs), max(ys)) if xs else None
    col = (rs // n, gs // n, bs // n) if n else None
    return tot, bb, col, n
