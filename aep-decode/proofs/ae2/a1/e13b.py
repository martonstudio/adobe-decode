from h import *
path = os.path.join(W, "e13.aep"); out2 = os.path.join(W, "e13_edit.aep")
if os.path.exists(out2): os.remove(out2)
p = py_aep.parse(path).project
sub = [c for c in p.compositions if c.name == "Sub"][0]
sub.remove_guide(0); sub.guides[0].position = 99.0
sub.guides[1].orientation_type = 0
p.save(out2)
q = py_aep.parse(out2).project
sub2 = [c for c in q.compositions if c.name == "Sub"][0]
print(sub2.guides, [f.guides for f in q.footages if f.name == "lines.png"])
ok, out, errs = render(out2, "E13", 0, tag="e13_edit"); print(ok, errs[:1])
