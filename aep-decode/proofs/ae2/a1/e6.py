from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
A = E.AlphaMode
def imp(p, f): return p.import_file(ImportOptions(os.path.join(MEDIA, f)))
def run(name, comp, builder, pts):
    path = os.path.join(W, f"e6_{name}.aep")
    if os.path.exists(path): os.remove(path)
    p = newproj(); items = builder(p); c, ls = footage_comp(p, comp, items); p.save(path)
    ok, out, errs = render(path, comp, 0)
    print(name, ok, pix(out, pts), errs[:2], flush=True)
def b_alpha(p):
    out = []
    for q, (mode, pc) in enumerate([(A.STRAIGHT, None), (A.PREMULTIPLIED, [0,0,0]), (A.PREMULTIPLIED, [1,1,1]), (A.IGNORE, None)]):
        it = imp(p, "alpha_half.png"); s = it.main_source; s.alpha_mode = mode
        if pc is not None: s.premul_color = pc
        out.append((it, q))
    return out
if __name__ == "__main__": run("alpha", "E6A", b_alpha, [(q[0], q[1]) for q in QUAD])
def b_split(p):
    out = []
    for q, (f, inv) in enumerate([("alpha_split.png", False), ("alpha_split.png", True), ("lines.png", False), ("lines.png", False)]):
        it = imp(p, f); it.main_source.invert_alpha = inv; out.append((it, q))
    return out
if __name__ == "__main__": run("invert", "E6B", b_split, [(QUAD[0][0]-16, QUAD[0][1]), (QUAD[0][0]+16, QUAD[0][1]), (QUAD[1][0]-16, QUAD[1][1]), (QUAD[1][0]+16, QUAD[1][1])])
