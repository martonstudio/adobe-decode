from e6 import *
M = r"C:\adobe_decode\media"
def vid(p, f): return p.import_file(ImportOptions(os.path.join(M, f)))
path = os.path.join(W, "e6d.aep")
if os.path.exists(path): os.remove(path)
p = newproj()
a0 = vid(p, "clipA_720p25_5s.mp4"); a1 = vid(p, "clipA_720p25_5s.mp4"); a1.main_source.remove_pulldown = E.PulldownPhase.WSSWW
print("pulldown", a1.main_source.remove_pulldown, a1.main_source.field_separation_type, a1.frame_rate, a1.duration)
c0 = vid(p, "clipC_prores_360p25_3s.mov"); c3 = vid(p, "clipC_prores_360p25_3s.mov"); c3.main_source.loop = 3
print("loop", c3.main_source.loop, c3.duration, c0.duration)
c = mkcomp(p, "E6D", 128, 128, 1.0)
for nm, it in (("A0", a0), ("A1", a1), ("C0", c0), ("C3", c3)):
    l = c.add(it); l.name = nm; l.enabled = False
cell(c, 0, value=0); cell(c, 1, value=100)
for i, nm in enumerate(("A0", "A1", "C0", "C3")):
    cell(c, 2 + i, expr=f'thisComp.layer("{nm}").source.duration * 10')
for i, nm in enumerate(("A0", "A1")):
    cell(c, 6 + i, expr=f'thisComp.layer("{nm}").source.frameDuration * 2000')
p.save(path)
ok, out, errs = render(path, "E6D", 0); print(ok, cells(out, 8), errs[:2])
