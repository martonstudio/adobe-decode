import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep.enums import *
CW, CH = 160, 120
def run(tag, variants, base_text="Ag\rAg", box=False, size=30):
    """variants: list of (label, text or None, setup(td) or None). cell 0 is control (setup None)."""
    app = py_aep.new("26.0x67"); p = app.project
    c = p.root_folder.add_comp(tag.upper(), 4*CW, 4*CH, 1.0, 1.0, 25.0)
    for i, (label, txt, setup, kind) in enumerate(variants):
        x, y = (i % 4) * CW, (i // 4) * CH
        text = txt if txt is not None else base_text
        if kind == "box":
            t = c.add_box_text([CW-20, CH-20], text)
            prop(t, "ADBE Position").value = [x + CW//2, y + CH//2, 0]
        elif kind == "vert":
            t = c.add_vertical_text(text)
            prop(t, "ADBE Position").value = [x + 100, y + 20, 0]
        else:
            t = c.add_text(text)
            prop(t, "ADBE Position").value = [x + 10, y + 45, 0]
        t.name = f"c{i}"
        td = t.text.source_text.value
        td.font_size = size
        if setup: setup(td)
    f = f"{W}\{tag}.aep"
    if os.path.exists(f): os.remove(f)
    p.save(f)
    mp4 = render(f, tag.upper(), tag)
    if not mp4: return None
    png(mp4, tag + ".png")
    d = frame(mp4, 4*CW, 4*CH)
    out = []
    for i, (label, *_ ) in enumerate(variants):
        r = cell(d, 4*CW, (i % 4) * CW, (i // 4) * CH, CW, CH)
        out.append(r); print(i, label, r)
    return out
