from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
def build(path, cm):
    p = newproj()
    it = p.import_file(ImportOptions(os.path.join(MEDIA, "lines.png")))
    sc = p.root_folder.add_comp("Sub", 64, 64, 1.0, 1.0, 25.0)
    it.comment = cm; sc.comment = cm; it.label = E.Label.RED if cm else E.Label.NONE; sc.label = it.label
    c = mkcomp(p, "E13", 128, 128, 1.0)
    l = c.add(it); l.name = "L"; l.enabled = False
    l2 = c.add(sc); l2.name = "S"; l2.enabled = False
    cell(c, 0, value=0); cell(c, 1, value=100)
    for i, ex in enumerate(['thisComp.layer("L").source.comment.length * 5', 'thisComp.layer("S").source.comment.length * 5',
                            'comp("Sub").comment.length * 5', 'thisComp.layer("L").source.label * 5', 'comp("Sub").label * 5']):
        cell(c, 2 + i, value=100, expr=ex)
    # guides
    sc.add_guide(0, 10.0); sc.add_guide(1, 20.0); sc.add_guide(1, 30.0)
    it.add_guide(0, 5.0)
    p.save(path); return p
path = os.path.join(W, "e13.aep")
if os.path.exists(path): os.remove(path)
build(path, "hello")
ok, out, errs = render(path, "E13", 0); print(ok, cells(out, 7), errs[:2])
q = py_aep.parse(path).project
sub = [c for c in q.compositions if c.name == "Sub"][0]
foot = q.footages[0] if q.footages[0].name == "lines.png" else [f for f in q.footages if f.name == "lines.png"][0]
print("readback", repr(sub.comment), sub.label, repr(foot.comment), foot.label, sub.guides, foot.guides)
# remove / set
sub.remove_guide(0); sub.guides[0].position = 99.0
print(sub.guides)
