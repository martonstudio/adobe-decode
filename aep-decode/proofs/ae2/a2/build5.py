import sys; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
from py_aep import ImportAsType
from py_aep.models.import_options import ImportOptions
a, p = newproj(); R = p.root_folder
W1=[1,1,1]
def solid(c, col, name, w, h, x=None, y=None):
    s = c.add_solid(col, name, w, h, 1.0)
    prop(s, "ADBE Position").value = [w/2 if x is None else x, h/2 if y is None else y, 0]; return s
pr = R.add_comp("PROBE5", 32, 32, 1.0, 1.0, 25.0)
def probe(i, expr):
    s = solid(pr, W1, f"p{i}", 8, 8, (i%4)*8+4, (i//4)*8+4); opacity(s).expression = expr
a1 = R.add_comp("FR10", 32, 32, 1.0, 1.0, 25.0); a1.frame_rate = 10
a2 = R.add_comp("FD10", 32, 32, 1.0, 1.0, 25.0); a2.frame_duration = 10
probe(0, 'comp("FR10").frameDuration*500')        # 0.1 -> 50
probe(1, 'comp("FD10").duration*100')              # 0.4 -> 40
probe(2, 'comp("FD10").frameDuration*500')         # 0.04 -> 20
# footage + MG
img = R.import_file(ImportOptions(r"C:\adobe_decode\media\still_1080.png")) if hasattr(R, "import_file") else p.import_file(ImportOptions(r"C:\adobe_decode\media\still_1080.png"))
mg = R.add_comp("MG", 64, 64, 1.0, 1.0, 25.0)
fl = mg.add(img); inner = R.add_comp("MGinner", 16, 16, 1.0, 1.0, 25.0); pl = mg.add(inner)
for L in (fl, pl, mg.add_text("x")):
    try: print(type(L).__name__, "can add", L.can_add_to_motion_graphics_template(mg))
    except Exception as e: print("can add err", e)
for L, nm in ((fl, None), (pl, "ctl name")):
    try:
        r = L.add_to_motion_graphics_template(mg) if nm is None else L.add_to_motion_graphics_template_as(mg, nm)
        print("added", type(L).__name__, r)
    except Exception as e: print("add err", type(L).__name__, e)
mg.motion_graphics_template_name = "A2 TPL"
print("controllers", mg.motion_graphics_template_controller_count, mg.motion_graphics_template_controller_names, mg.motion_graphics_template_name)
for c in mg.motion_graphics_controllers: print(type(c).__name__, c.name, [a for a in dir(c) if not a.startswith('_')][:15])
p.save(sys.argv[1])
a_ = py_aep.parse(sys.argv[1]).project
m2 = next(c for c in a_.compositions if c.name == "MG"); print("reread", m2.motion_graphics_template_name, m2.motion_graphics_template_controller_names)
