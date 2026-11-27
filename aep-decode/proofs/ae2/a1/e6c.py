from e6 import *
F = E.FieldSeparationType
def b_fields(p):
    out = []
    for q, (ft, hq) in enumerate([(F.OFF, False), (F.UPPER_FIELD_FIRST, False), (F.LOWER_FIELD_FIRST, False), (F.UPPER_FIELD_FIRST, True)]):
        it = imp(p, "lines.png"); s = it.main_source; s.field_separation_type = ft
        if ft != F.OFF: s.high_quality_field_separation = hq
        out.append((it, q))
    return out
pts = []
for q in QUAD: pts += [(q[0], q[1]-1), (q[0], q[1]), (q[0], q[1]+1)]
if __name__ == "__main__": run("fields", "E6C", b_fields, pts)
