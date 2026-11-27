import sys, json; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
from py_aep import LightType as LT
out = sys.argv[1]
a, p = newproj(); R = p.root_folder
W1=[1,1,1]
def solid(c, col, name, w, h, x=None, y=None):
    s = c.add_solid(col, name, w, h, 1.0)
    prop(s, "ADBE Position").value = [w/2 if x is None else x, h/2 if y is None else y, 0]; return s
def pos(l, x, y, z=0): prop(l, "ADBE Position").value = [x, y, z]
def grp(l, mn): return next(g for g in l.properties if g.match_name == mn)
def sub(g, mn): return next(q for q in g.properties if q.match_name == mn)
r = R.add_comp("RES", 64, 64, 1.0, 1.0, 25.0); solid(r, W1, "s", 64, 64); r.resolution_factor = [2, 2]
r0 = R.add_comp("RES0", 64, 64, 1.0, 1.0, 25.0); solid(r0, W1, "s", 64, 64)
wa = R.add_comp("WA", 32, 32, 1.0, 1.0, 25.0); s = solid(wa, W1, "s", 32, 32); opacity(s).expression = "time*100"
wa.work_area_start = 0.2; wa.work_area_duration = 0.4
print("wa", wa.work_area_start, wa.work_area_duration, wa.duration)
# preserve nested resolution
par = R.add_comp("PNRP", 64, 64, 1.0, 1.0, 25.0); par.resolution_factor = [2, 2]
for k, x in (("T", 16), ("C", 48)):
    inn = R.add_comp("pnr_"+k, 32, 32, 1.0, 1.0, 25.0); inn.preserve_nested_resolution = (k == "T")
    s = solid(inn, [.5,.5,.5], "g", 32, 32); n = s.effects.add_property("ADBE Noise")
    l = par.add(inn); pos(l, x, 16)
    print([q.match_name for q in n.properties][:6])
    amt = next(q for q in n.properties if q.match_name.endswith("-0001")); amt.value = 100.0
# mesh
m = R.add_comp("MESH", 64, 64, 1.0, 1.0, 25.0)
ml = m.add_parametric_mesh("cube", mesh_type=py_aep.ParametricMeshType.CUBE); print("mesh", type(ml).__name__, ml.three_d_layer)
# renderers
for rn in p.root_folder.add_comp("tmp", 8, 8, 1, 1, 25).renderers: pass
for i, rn in enumerate(["ADBE Advanced 3d", "ADBE Calder", "ADBE Ernst", "ADBE Picasso"]):
    c = R.add_comp("RND%d" % i, 32, 32, 1.0, 1.0, 25.0); c.renderer = rn
    rc = solid(c, [.8,.8,.8], "recv", 32, 32); rc.three_d_layer = True; pos(rc, 16, 16, 30)
    k = solid(c, W1, "cast", 8, 8); k.three_d_layer = True; pos(k, 12, 12, 0)
    sub(grp(k, "ADBE Material Options Group"), "ADBE Casts Shadows").value = 1.0
    lg = c.add_light("L", [16, 16]); lg.light_type = LT.SPOT; pos(lg, 4, 4, -60)
    og = grp(lg, "ADBE Light Options Group"); sub(og, "ADBE Casts Shadows").value = 1.0; sub(og, "ADBE Light Cone Angle").value = 120.0
    print(i, c.renderer)
p.save(out)
