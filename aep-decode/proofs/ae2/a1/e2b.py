from h import *
import py_aep.enums as E
def build(path, evs, bpc, bypass=False):
    p = newproj(); p.bits_per_channel = bpc
    c = mkcomp(p, "E2B")
    g = cell(c, 2, color=(0.4,0.4,0.4))
    for ev in evs:
        a = c.add_solid([1,1,1], f"adj{ev}", 128, 128, 1.0); a.adjustment_layer = True
        fx = a.effects.add_property("ADBE Exposure2")
        next(q for q in fx.properties if q.match_name == "ADBE Exposure2-0003").value = ev
    p.save(path)
B=E.BitsPerChannel
for name, evs, bpc in [("q8", [-12.0, 12.0], B.EIGHT), ("q16", [-12.0, 12.0], B.SIXTEEN), ("q32", [-12.0, 12.0], B.THIRTY_TWO)]:
    path=os.path.join(W,f"e2b_{name}.aep")
    if os.path.exists(path): os.remove(path)
    build(path, evs, bpc)
    ok,out,errs=render(path,"E2B",0)
    print(name, ok, rgb_cells(out,[(20,4)]), errs[:1])
