from h import *
from py_aep.models.import_options import ImportOptions
p = newproj()
its = [p.import_file(ImportOptions(os.path.join(MEDIA, "lines.png"))) for _ in range(3)]
its.append(p.import_file(ImportOptions(os.path.join(MEDIA, "alpha_half.png"))))
its[2].name = "dupe_renamed"
c, ls = footage_comp(p, "E12", [(its[0], 0), (its[1], 1), (its[2], 2), (its[3], 3)])
for l, n in zip(ls, ("L0", "L1", "L2", "L3")): l.name = n
cell(c, 0, value=0)  # harmless
before = len(p.footages)
removed = p.consolidate_footage()
print("before", before, "removed", removed, "after", len(p.footages), [f.name for f in p.footages])
path = os.path.join(W, "e12.aep")
if os.path.exists(path): os.remove(path)
p.save(path)
q = py_aep.parse(path).project
print("reparsed footages", len(q.footages), [(l.name, l.source.name) for l in q.compositions[0].layers])
ok, out, errs = render(path, "E12", 0); print(ok, pix(out, [(32,32),(96,32),(32,96),(96,96)]), errs[:2])
