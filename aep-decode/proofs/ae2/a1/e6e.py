from e6 import *
F = E.FieldSeparationType
def b(p):
    out = []
    for q, (ft, hq) in enumerate([(F.OFF, False), (F.UPPER_FIELD_FIRST, False), (F.UPPER_FIELD_FIRST, True), (F.LOWER_FIELD_FIRST, True)]):
        it = imp(p, "noise_rows.png"); s = it.main_source; s.field_separation_type = ft
        if ft != F.OFF: s.high_quality_field_separation = hq
        out.append((it, q))
    return out
pts = []
for q in QUAD: pts += [(q[0], q[1]+k) for k in range(-3, 3)]
path = os.path.join(W, "e6e.aep")
p = newproj(); items = b(p); c, ls = footage_comp(p, "E6E", items); p.save(path)
ok, out, errs = render(path, "E6E", 0)
v = [x[0] for x in pix(out, pts)]
for i in range(4): print(i, v[i*6:(i+1)*6])
