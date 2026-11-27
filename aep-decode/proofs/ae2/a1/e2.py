import sys; from h import *
import py_aep.enums as E
PTS = [(CELL*i+4, 4) for i in range(16)]
def build(path, **settings):
    p = newproj()
    for k, v in settings.items(): setattr(p, k, v)
    c = mkcomp(p, "E2")
    # bits probe at cell 2: gray 0.4, then exposure -6 and +6 stops by two adjustment layers (only cell 2 is non-black)
    g = cell(c, 2, color=(0.4,0.4,0.4))
    for ev in (-6.0, 6.0):
        a = c.add_solid([1,1,1], f"adj{ev}", 128, 128, 1.0); a.adjustment_layer = True
        fx = a.effects.add_property("ADBE Exposure2")
        next(q for q in fx.properties if q.match_name == "ADBE Exposure2-0003").value = ev
    cell(c, 0, value=0); cell(c, 1, value=100)
    # blend probe at cell 3: gray 0.5 under white 50 percent
    cell(c, 3, color=(0.5,0.5,0.5)); cell(c, 3, value=50)
    # colour probe at cell 4: saturated colour; cell 5 dark gray
    cell(c, 4, color=(0.9,0.3,0.1)); cell(c, 5, color=(0.2,0.2,0.2))
    # over-bright: cell 6 gray 0.75 added twice (Add) then nothing
    p.save(path)
def run(name, **s):
    path = os.path.join(W, f"e2_{name}.aep")
    if os.path.exists(path): os.remove(path)
    build(path, **s)
    ok, out, errs = render(path, "E2", 0)
    pt = rgb_cells(out, PTS[:6])
    print(name, ok, pt, errs[:2], flush=True)
if __name__ == "__main__":
    prof = [x for x in py_aep.new("26.0x67").project.list_color_profiles()]
    print([x for x in prof if 'sRGB' in x or 'ProPhoto' in x or '709' in x or 'Display P3' in x][:12])
    B = E.BitsPerChannel
    run("b8", bits_per_channel=B.EIGHT)
    run("b16", bits_per_channel=B.SIXTEEN)
    run("b32", bits_per_channel=B.THIRTY_TWO)
