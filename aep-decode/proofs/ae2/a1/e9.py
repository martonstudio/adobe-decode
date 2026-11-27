from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
path = os.path.join(W, "e9.aep")
if os.path.exists(path): os.remove(path)
p = newproj()
def lines(): return p.import_file(ImportOptions(os.path.join(MEDIA, "lines.png")))
a = lines(); a.set_proxy(os.path.join(MEDIA, "seq_003.png")); print("a", a.use_proxy, type(a.proxy_source).__name__)
b = lines(); b.set_proxy_with_solid([0.0, 1.0, 0.0], "PS", 64, 64, 1.0); print("b", b.use_proxy, type(b.proxy_source).__name__)
c = lines(); c.set_proxy_with_sequence(os.path.join(MEDIA, "seq_005.png")); print("c", c.use_proxy, c.proxy_source.__class__.__name__)
d = lines(); d.set_proxy(os.path.join(MEDIA, "seq_003.png")); d.set_proxy_to_none(); print("d", d.use_proxy, d.proxy_source)
e = lines(); e.set_proxy(os.path.join(MEDIA, "seq_003.png")); e.use_proxy = False; print("e", e.use_proxy, type(e.proxy_source).__name__)
f = lines(); f.set_proxy_with_placeholder("PXY", 64, 64, 25.0, 1.0); print("f", f.use_proxy)
cm, ls = footage_comp(p, "E9", [(a, 0), (b, 1), (c, 2), (d, 3)])
cm2, ls2 = footage_comp(p, "E9B", [(e, 0), (lines(), 1)])
cm3, ls3 = footage_comp(p, "E9C", [(f, 0)])
p.save(path)
for tmpl in ("Current Settings", "Best Settings"):
    ok, out, errs = render(path, "E9", 5, tag="e9_" + tmpl.split()[0], extra=["-RStemplate", tmpl]); print(tmpl, ok, pix(out, [(32,32),(96,32),(32,96),(96,96)]), errs[:2])
ok, out, errs = render(path, "E9B", 5, tag="e9b", extra=["-RStemplate", "Current Settings"]); print("E9B", ok, pix(out, [(32,32),(96,32)]), errs[:2])
ok, out, errs = render(path, "E9C", 5, tag="e9c", extra=["-RStemplate", "Current Settings"]); print("E9C", ok, errs[:3])
