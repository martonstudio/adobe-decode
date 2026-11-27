from h import *
from py_aep.models.import_options import ImportOptions
M = r"C:\adobe_decode\media"
def build(path, pa, w, h, fd, fpa):
    p = newproj()
    t1 = p.root_folder.add_comp("T1", 64, 64, 1.0, 1.0, 25.0)
    t1.width = w; t1.height = h; t1.pixel_aspect = pa
    t2 = p.root_folder.add_comp("T2", 64, 64, 2.0, 25.0 * 2, 25.0) if False else p.root_folder.add_comp("T2", 64, 64, 1.0, 2.0, 25.0)
    t2.frame_duration = fd
    img = p.import_file(ImportOptions(os.path.join(M, "still_1080.png")))
    img.pixel_aspect = fpa
    c = mkcomp(p, "E5")
    lay = c.add(img) if hasattr(c, "add") else None
    cell(c, 0, value=0); cell(c, 1, value=100)
    cell(c, 2, expr='comp("T1").width / 4')
    cell(c, 3, expr='comp("T1").height / 3')
    cell(c, 4, expr='comp("T1").pixelAspect * 25')
    cell(c, 5, expr='comp("T2").duration * 10')
    cell(c, 6, expr='comp("T2").frameDuration * 1000')
    cell(c, 7, expr='thisComp.layer(1).source.pixelAspect * 25') if False else None
    # footage pixel aspect probe lives in a layer that is below the cells; add as layer index lookup by name
    lay.name = "IMG"; lay.enabled = False
    cell(c, 7, expr='thisComp.layer("IMG").source.pixelAspect * 25')
    p.save(path)
for name, args in [("a", (2.0, 200, 150, 75, 2.0)), ("b", (1.0, 100, 90, 50, 1.0))]:
    path = os.path.join(W, f"e5_{name}.aep")
    if os.path.exists(path): os.remove(path)
    build(path, *args)
    ok, out, errs = render(path, "E5", 0)
    print(name, ok, cells(out, 8), errs[:2])
