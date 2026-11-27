from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
M = r"C:\adobe_decode\media"
path = os.path.join(W, "e7.aep")
if os.path.exists(path): os.remove(path)
p = newproj()
# placeholder import
ph = p.import_placeholder("PH", 64, 64, 25.0, 2.0)
print("ph", ph.name, ph.width, ph.height, ph.frame_rate, ph.duration, type(ph.main_source).__name__)
# replace_with_placeholder on a PNG footage
im1 = p.import_file(ImportOptions(os.path.join(MEDIA, "lines.png"))); im1.replace_with_placeholder("PH2", 64, 64, 25.0, 3.0)
print("rwp", type(im1.main_source).__name__, im1.name, im1.duration)
# replace_with_solid
im2 = p.import_file(ImportOptions(os.path.join(MEDIA, "lines.png"))); im2.replace_with_solid([0.0, 1.0, 0.0], "SolidRep", 64, 64, 1.0)
print("rws", type(im2.main_source).__name__, im2.name, im2.main_source.color)
# SolidSource.color set later
im3 = p.import_file(ImportOptions(os.path.join(MEDIA, "lines.png"))); im3.replace_with_solid([1.0, 0.0, 0.0], "SolidCol", 64, 64, 1.0)
im3.main_source.color = [0.0, 0.0, 1.0]
print("color", im3.main_source.color)
# replace_with_sequence
im4 = p.import_file(ImportOptions(os.path.join(MEDIA, "lines.png"))); im4.replace_with_sequence(os.path.join(MEDIA, "seq_003.png"))
print("rwseq", type(im4.main_source).__name__, im4.name, im4.duration, im4.width)
c, ls = footage_comp(p, "E7", [(im2, 1), (im3, 2), (im4, 3)])
c2 = mkcomp(p, "E7P"); lp = c2.add(ph); lp.name = "PH"; lp.enabled = False
lq = c2.add(im1); lq.name = "PH2"; lq.enabled = False
cell(c2, 0, value=0); cell(c2, 1, value=100)
cell(c2, 2, expr='thisComp.layer("PH").source.width')            # 64 -> 64
cell(c2, 3, expr='thisComp.layer("PH").source.duration * 10')    # 2 s -> 20
cell(c2, 4, expr='thisComp.layer("PH2").source.duration * 10')   # 3 s -> 30
cell(c2, 5, expr='thisComp.layer("PH").source.name.length * 10') # PH -> 20
cell(c2, 6, expr='thisComp.layer("PH2").source.frameDuration * 1000') # 40
# probes to the right side strip: use cells over a region not covered? place probes on top at row 0 cells (top of quadrant 0/1 overlap) -> use separate comp
p.save(path)
ok, out, errs = render(path, "E7P", 0, tag="e7p"); print("E7P", ok, cells(out, 7), errs[:2])
ok, out, errs = render(path, "E7", 0)
pts = [(96, 32), (32, 96), (96, 96), (32, 32)]
print("E7", ok, pix(out, pts), errs[:2])
