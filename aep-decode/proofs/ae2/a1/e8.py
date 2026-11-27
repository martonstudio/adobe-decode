from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
path = os.path.join(W, "e8.aep")
if os.path.exists(path): os.remove(path)
p = newproj()
def opts(f, **kw):
    o = ImportOptions(os.path.join(MEDIA, f))
    for k, v in kw.items(): setattr(o, k, v)
    return o
o = opts("seq_003.png"); print("numbered", o.is_file_name_numbered(), o.sequence, o.force_alphabetical, o.range_start, o.range_end)
A = p.import_file(opts("seq_003.png", sequence=True)); print("A", A.name, A.duration, A.frame_duration, A.main_source.is_still if hasattr(A.main_source,'is_still') else '')
B = opts("seq_003.png", sequence=True); B.range_start = 3; B.range_end = 6
print("B opts", B.range_start, B.range_end)
B = p.import_file(B); print("B", B.name, B.duration)
C = p.import_file(opts("seq_003.png", sequence=False)); print("C", C.name, C.duration)
o = opts("ab/ab_a.png", sequence=True, force_alphabetical=True); print("D numbered", o.is_file_name_numbered())
D = p.import_file(o); print("D", D.name, D.duration)
try:
    p.import_file(opts("ab/ab_a.png", sequence=True, force_alphabetical=False))
except ValueError as e: print("Dn raises", e)
c, ls = footage_comp(p, "E8", [(A, 0), (B, 1), (C, 2), (D, 3)], dur=0.4)
c2 = mkcomp(p, "E8P"); 
for nm, it in (("A", A), ("B", B), ("C", C), ("D", D)):
    l = c2.add(it); l.name = nm; l.enabled = False
cell(c2, 0, value=0); cell(c2, 1, value=100)
for i, nm in enumerate(("A", "B", "C", "D")):
    cell(c2, 2 + i, expr=f'thisComp.layer("{nm}").source.duration * 100')
p.save(path)
ok, out, errs = render(path, "E8", 1); print("E8", ok, pix(out, [(32,32),(96,32),(32,96),(96,96)]), errs[:2])
ok, out, errs = render(path, "E8P", 0, tag="e8p"); print("E8P", ok, cells(out, 6), errs[:2])
