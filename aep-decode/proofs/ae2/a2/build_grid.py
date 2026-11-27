import sys, json; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
from py_aep import AutoOrientType as AO, BlendingMode as BM, LayerSamplingQuality as SQ, TrackMatteType as TM, LightType as LT
out = sys.argv[1]
a, p = newproj()
R = p.root_folder
cells = []   # (key, comp)
def cc(key, w=32, h=32, fps=25.0, dur=1.0):
    c = R.add_comp("c_"+key, w, h, 1.0, dur, fps); cells.append((key, c)); return c
def solid(c, col, name, w, h, x=None, y=None):
    s = c.add_solid(col, name, w, h, 1.0)
    prop(s, "ADBE Position").value = [w/2 if x is None else x, h/2 if y is None else y, 0]
    return s
def pos(l, x, y, z=0): prop(l, "ADBE Position").value = [x, y, z]
W1=[1,1,1]; G5=[.5,.5,.5]; G3=[.3,.3,.3]; G6=[.6,.6,.6]
# A adjustment
for k in "TC":
    c = cc("adj"+k); solid(c, W1, "base", 32, 32)
    adj = solid(c, G5, "adj", 32, 32); adj.effects.add_property("ADBE Invert")
    if k == "T": adj.adjustment_layer = True
# B blend
for k in "TC":
    c = cc("blend"+k); solid(c, G5, "b", 32, 32); t = solid(c, G5, "t", 32, 32)
    if k == "T": t.blending_mode = BM.MULTIPLY
# C effects_active
for k in "TC":
    c = cc("fx"+k); s = solid(c, W1, "s", 32, 32); s.effects.add_property("ADBE Invert")
    if k == "T": s.effects_active = False
# D preserve transparency
for k in "TC":
    c = cc("pt"+k); solid(c, W1, "b", 16, 32, 8, 16); t = solid(c, W1, "t", 32, 32)
    if k == "T": t.preserve_transparency = True
# E time remap
tri = R.add_comp("TRinner", 32, 32, 1.0, 1.0, 25.0)
s = solid(tri, W1, "s", 32, 32); opacity(s).expression = "time*100"
for k in "TC":
    c = cc("tr"+k); l = c.add(tri); pos(l, 16, 16)
    if k == "T":
        l.time_remap_enabled = True
        tr = l.property("ADBE Time Remapping"); tr.set_value_at_time(0.0, 0.8); tr.set_value_at_time(1.0, 0.8)
# F collapse
cti = R.add_comp("CTinner", 4, 4, 1.0, 1.0, 25.0); solid(cti, W1, "s", 4, 4, 2.5, 2)
for k in "TC":
    c = cc("col"+k); l = c.add(cti); pos(l, 16, 16); prop(l, "ADBE Scale").value = [800.0, 800.0, 100.0]
    if k == "T": l.collapse_transformation = True
# G sampling
sqi = R.add_comp("SQinner", 4, 4, 1.0, 1.0, 25.0); solid(sqi, W1, "s", 2, 4, 1, 2)
for k, q in (("T", SQ.BICUBIC), ("C", SQ.BILINEAR)):
    c = cc("sq"+k); l = c.add(sqi); pos(l, 16, 16); prop(l, "ADBE Scale").value = [800.0, 800.0, 100.0]; l.sampling_quality = q
# H auto orient
for k in "TC":
    c = cc("ao"+k); s = solid(c, W1, "bar", 10, 2); P = prop(s, "ADBE Position")
    P.set_value_at_time(0.0, [6, 6, 0]); P.set_value_at_time(1.0, [10, 10, 0])
    if k == "T": s.auto_orient = AO.ALONG_PATH
# I parent with jump
for k in "TC":
    c = cc("pj"+k); n = c.add_null(); pos(n, 4, 4); prop(n, "ADBE Anchor Point").value = [0, 0, 0]
    ch = solid(c, W1, "ch", 4, 4, 8, 8)
    if k == "T": ch.set_parent_with_jump(n)
    else: ch.parent = n
# J move to beginning
for k in "TC":
    c = cc("mb"+k); a_ = solid(c, W1, "A", 32, 32); b_ = solid(c, G3, "B", 32, 32)
    if k == "T": a_.move_to_beginning()
# K move after
for k in "TC":
    c = cc("ma"+k); a_ = solid(c, W1, "A", 32, 32); b_ = solid(c, G3, "B", 32, 32); c_ = solid(c, G6, "C", 32, 32)
    if k == "T": c_.move_after(b_)
# L remove track matte
for k in "TC":
    c = cc("tm"+k); f = solid(c, W1, "fill", 32, 32); m = solid(c, W1, "matte", 16, 32, 8, 16)
    f.set_track_matte(m, TM.ALPHA)
    if k == "T": f.remove_track_matte()
# M motion blur variants
def mbcomp(key, mb=True, ang=360, ph=-180, spf=16, lim=128, lmb=True):
    inner = R.add_comp("mbi_"+key, 32, 32, 1.0, 1.0, 25.0)
    inner.motion_blur = mb; inner.shutter_angle = ang; inner.shutter_phase = ph
    inner.motion_blur_samples_per_frame = spf; inner.motion_blur_adaptive_sample_limit = lim
    s = solid(inner, W1, "bar", 2, 32); prop(s, "ADBE Position").expression = "[16 + (time-0.04)*300, 16]"; s.motion_blur = lmb
    c = cc("mbv_"+key); l = c.add(inner); pos(l, 16, 16)
mbcomp("off", mb=False); mbcomp("a360"); mbcomp("a180", ang=180, ph=-90); mbcomp("ph0", ang=180, ph=0)
mbcomp("s2", spf=2, lim=2); mbcomp("s2l128", spf=2, lim=128); mbcomp("lyroff", lmb=False)
# N preserve nested frame rate
for k in "TC":
    inr = R.add_comp("inr_"+k, 32, 32, 1.0, 1.0, 5.0); s = solid(inr, W1, "s", 32, 32); opacity(s).expression = "Math.min(100, time*500)"
    inr.preserve_nested_frame_rate = (k == "T")
    c = cc("pfr"+k); l = c.add(inr); pos(l, 16, 16)
# O lights
def lightcell(key, ltype, inten, lx=0, ly=0, lz=-32):
    c = cc("lt_"+key); s = solid(c, W1, "s", 32, 32); s.three_d_layer = True; pos(s, 16, 16, 0)
    if ltype is not None:
        l = c.add_light("L", [16, 16]); l.light_type = ltype; pos(l, lx, ly, lz)
        prop_l = next(g for g in l.properties if g.match_name == "ADBE Light Options Group")
        next(q for q in prop_l.properties if q.match_name == "ADBE Light Intensity").value = inten
lightcell("amb", LT.AMBIENT, 50.0); lightcell("par", LT.PARALLEL, 100.0); lightcell("spot", LT.SPOT, 100.0)
lightcell("pt", LT.POINT, 100.0); lightcell("none", None, 0)
# P camera
for k in "TC":
    c = cc("cam"+k); s = solid(c, W1, "s", 16, 16); s.three_d_layer = True; pos(s, 16, 16, 0)
    if k == "T":
        cam = c.add_camera("Cam", [16, 16]); pos(cam, 16, 16, -64)
        g = next(g for g in cam.properties if g.match_name == "ADBE Camera Options Group")
        next(q for q in g.properties if q.match_name == "ADBE Camera Zoom").value = 32.0
# Q text
def settext(tl, size):
    d = tl["ADBE Text Properties"]["ADBE Text Document"].value
    d.font_size = size
for key, fn in (("txtH", lambda c: c.add_text("HHHH")), ("txtV", lambda c: c.add_vertical_text("HHHH")),
                ("btxH", lambda c: c.add_box_text([28, 28], "HHHH")), ("btxV", lambda c: c.add_vertical_box_text([28, 28], "HHHH"))):
    c = cc(key); tl = fn(c)
    try: settext(tl, 8)
    except Exception as e: print("settext", key, e)
    if key.startswith("txt"): pos(tl, 16, 16)
# S solo
for k in "TC":
    c = cc("solo"+k); a_ = solid(c, W1, "A", 32, 32); b_ = solid(c, G3, "B", 32, 32)
    if k == "T": a_.solo = True
# probes
srcs = {}
def src(name, **kw):
    c = R.add_comp(name, 32, 32, 1.0, 1.0, 25.0); srcs[name] = c; return c
s0 = src("SRC0")
src("SRCdst").display_start_time = 3.0
src("SRCdsf").display_start_frame = 50
src("SRCfd").frame_duration = 10
x = src("SRCsh"); x.shutter_angle = 90; x.shutter_phase = -45
src("SRCbg").bg_color = [0.2, 0.4, 0.6]
def probe(key, expr):
    c = cc("pr_"+key); s = solid(c, W1, "s", 32, 32); opacity(s).expression = expr
probe("bgR", 'comp("SRCbg").bgColor[0]*100'); probe("bgB", 'comp("SRCbg").bgColor[2]*100')
probe("dst", 'comp("SRCdst").displayStartTime*10'); probe("dsf", 'comp("SRCdsf").displayStartTime*10')
probe("fd", 'comp("SRCfd").frameDuration*500'); probe("fd0", 'comp("SRC0").frameDuration*500')
probe("sa", 'comp("SRCsh").shutterAngle/2'); probe("sa0", 'comp("SRC0").shutterAngle/2')
probe("sp", '(comp("SRCsh").shutterPhase+90)/2'); probe("sp0", '(comp("SRC0").shutterPhase+90)/2')
grid = R.add_comp("GRID", 256, 256, 1.0, 1.0, 25.0)
meta = {}
for i, (key, c) in enumerate(cells):
    col, row = i % 8, i // 8
    l = grid.add(c); pos(l, col*32+16, row*32+16); meta[key] = (col, row)
json.dump(meta, open(out + ".json", "w"))
p.save(out)
print(len(cells), "cells; fd frame_rate", srcs["SRCfd"].frame_rate, "dsf", srcs["SRCdsf"].display_start_time, srcs["SRCfd"].frame_duration)
