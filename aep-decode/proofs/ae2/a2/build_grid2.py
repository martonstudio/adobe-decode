import sys, json; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
from py_aep import LayerQuality as LQ, LightType as LT
out = sys.argv[1]
a, p = newproj(); R = p.root_folder
cells = []
def cc(key, w=32, h=32):
    c = R.add_comp("c_"+key, w, h, 1.0, 1.0, 25.0); cells.append((key, c)); return c
def solid(c, col, name, w, h, x=None, y=None):
    s = c.add_solid(col, name, w, h, 1.0)
    prop(s, "ADBE Position").value = [w/2 if x is None else x, h/2 if y is None else y, 0]; return s
def pos(l, x, y, z=0): prop(l, "ADBE Position").value = [x, y, z]
W1=[1,1,1]
def grp(l, mn): return next(g for g in l.properties if g.match_name == mn)
def sub(g, mn): return next(q for q in g.properties if q.match_name == mn)
# comp-level motion blur switch under Current Settings
for key, mb in (("mbsw_off", False), ("mbsw_on", True)):
    inner = R.add_comp("mbi_"+key, 32, 32, 1.0, 1.0, 25.0); inner.motion_blur = mb
    inner.shutter_angle = 360; inner.shutter_phase = -180
    s = solid(inner, W1, "bar", 2, 32); prop(s, "ADBE Position").expression = "[16 + (time-0.04)*300, 16]"; s.motion_blur = True
    c = cc(key); l = c.add(inner); pos(l, 16, 16)
# layer quality
for key, q in (("qW", LQ.WIREFRAME), ("qD", LQ.DRAFT), ("qB", LQ.BEST)):
    c = cc(key); s = solid(c, W1, "s", 16, 16, 16, 16); prop(s, "ADBE Rotate Z").value = 20.0; s.quality = q
# draft3d / shadows
for key, d3, shadow in (("shOff", False, True), ("shOn", True, True), ("shNone", False, False)):
    c = cc(key); c.draft3d = d3
    r = solid(c, [.8,.8,.8], "recv", 32, 32); r.three_d_layer = True; pos(r, 16, 16, 30)
    k = solid(c, W1, "cast", 8, 8); k.three_d_layer = True; pos(k, 12, 12, 0)
    sub(grp(k, "ADBE Material Options Group"), "ADBE Casts Shadows").value = 1.0
    lg = c.add_light("L", [16, 16]); lg.light_type = LT.SPOT; pos(lg, 4, 4, -60)
    og = grp(lg, "ADBE Light Options Group"); sub(og, "ADBE Casts Shadows").value = 1.0 if shadow else 0.0
    sub(og, "ADBE Light Cone Angle").value = 120.0
# 3D per char
for key, f in (("t3dT", True), ("t3dC", False)):
    c = cc(key); t = c.add_text("HHHH"); t["ADBE Text Properties"]["ADBE Text Document"].value.font_size = 8
    pos(t, 3, 20); prop(t, "ADBE Rotate Y").value = 60.0
    t.three_d_per_char = f
# UI-only values (written, saved, rendered by aerender, re-read)
ui = R.add_comp("UIVALS", 32, 32, 1.0, 1.0, 25.0)
ui.drop_frame = True; ui.hide_shy_layers = True; ui.motion_graphics_template_name = "A2 TEMPLATE"
ul = solid(ui, W1, "uil", 32, 32); ul.comment = "A2 comment"; ul.label = py_aep.Label(9); ul.locked = True; ul.shy = True
ul2 = solid(ui, [.5,.5,.5], "uil2", 32, 32); ul2.environment_layer = True
t = ui.add_text("T"); t.three_d_per_char = True
ok = ul.can_add_to_motion_graphics_template(ui); print("can add MG", ok)
grid = R.add_comp("GRID2", 256, 256, 1.0, 1.0, 25.0); grid.motion_blur = True
meta = {}
for i, (key, c) in enumerate(cells):
    col, row = i % 8, i // 8
    l = grid.add(c); pos(l, col*32+16, row*32+16); meta[key] = (col, row)
l = grid.add(ui); pos(l, 240, 240)
json.dump(meta, open(out + ".json", "w")); p.save(out); print(len(cells), "cells")
