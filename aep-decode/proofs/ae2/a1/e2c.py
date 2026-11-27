from h import *
import py_aep.enums as E
B=E.BitsPerChannel
def build(path, bpc):
    p = newproj(); p.bits_per_channel = bpc
    c = mkcomp(p, "E2C")
    g1 = cell(c, 2, color=(0.8,0.8,0.8))
    g2 = cell(c, 2, color=(0.8,0.8,0.8)); g2.blending_mode = E.BlendingMode.ADD
    a = c.add_solid([1,1,1], "adj", 128, 128, 1.0); a.adjustment_layer = True
    fx = a.effects.add_property("ADBE Exposure2")
    next(q for q in fx.properties if q.match_name == "ADBE Exposure2-0003").value = -2.0
    p.save(path)
for name,bpc in [("c8",B.EIGHT),("c16",B.SIXTEEN),("c32",B.THIRTY_TWO)]:
    path=os.path.join(W,f"e2c_{name}.aep")
    if os.path.exists(path): os.remove(path)
    build(path,bpc); ok,out,errs=render(path,"E2C",0); print(name,ok,rgb_cells(out,[(20,4)]),errs[:1])
