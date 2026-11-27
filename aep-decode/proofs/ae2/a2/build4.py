import sys; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
a, p = newproj(); R = p.root_folder
W1=[1,1,1]
def solid(c, col, name, w, h, x=None, y=None):
    s = c.add_solid(col, name, w, h, 1.0)
    prop(s, "ADBE Position").value = [w/2 if x is None else x, h/2 if y is None else y, 0]; return s
# preserve nested resolution via inner comp's own resolution factor
par = R.add_comp("PNRP2", 64, 64, 1.0, 1.0, 25.0)
for k, y in (("T", 16), ("C", 48)):
    inn = R.add_comp("pnr2_"+k, 64, 32, 1.0, 1.0, 25.0); inn.resolution_factor = [2, 2]; inn.preserve_nested_resolution = (k == "T")
    solid(inn, W1, "g", 17, 32, 8.5, 16)
    l = par.add(inn); prop(l, "ADBE Position").value = [32, y, 0]
# mesh attempts
for name, t, rn in (("M_sph", py_aep.ParametricMeshType.SPHERE, None), ("M_cube_calder", py_aep.ParametricMeshType.CUBE, "ADBE Calder")):
    c = R.add_comp(name, 64, 64, 1.0, 1.0, 25.0)
    if rn: c.renderer = rn
    m = c.add_parametric_mesh("m", mesh_type=t)
    print(name, [g.match_name for g in m.properties])
p.save(sys.argv[1])
