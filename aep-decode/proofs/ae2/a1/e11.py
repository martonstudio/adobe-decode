from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
def build(path, fix):
    p = newproj(); c = mkcomp(p, "E11", 128, 128, 1.0)
    cell(c, 0, value=0); cell(c, 1, value=100)
    t = cell(c, 9, value=40, name="Target")        # cell 9 shows 40 percent
    t.enabled = True
    cell(c, 2, value=100, expr='thisComp.layer("Gone").transform.opacity')
    cell(c, 3, value=100, expr="thisComp.layer('Gone').transform.opacity")
    if fix: p.auto_fix_expressions("Gone", "Target")
    p.save(path)
for fix in (False, True):
    path = os.path.join(W, f"e11_{'fix' if fix else 'ctrl'}.aep")
    if os.path.exists(path): os.remove(path)
    build(path, fix); ok, out, errs = render(path, "E11", 0, tag=os.path.basename(path)[:-4]); print(fix, ok, cells(out, 10), errs[:1])
