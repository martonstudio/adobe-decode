# Build an After Effects comp from a deconstructed PSD folder (layers.json): shapes -> shape layers,
# text -> text layers, images -> PNG footage (with aep-decode fix_png) or one-layer PSD copies.
# CLI (new project):  uv run --with "py-aep @ git+...@e12a451" build_ae_from_decon.py <decon_dir> <comp_name> <out.aep> [fps] [duration]
# Baked route (bake_element.py): add  --manifest baked.json  to build one image layer per element (plus editable text).
# In a script:        from build_ae_from_decon import build; comp = build(project, decon_dir, name, fps, dur, folder=None)
import json, math, os, sys
import py_aep
from py_aep import ImportAsType
from py_aep.models.import_options import ImportOptions
from py_aep.models.properties.shape import Shape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "aep-decode", "tools"))
JUST = {"left": py_aep.ParagraphJustification.LEFT_JUSTIFY, "center": py_aep.ParagraphJustification.CENTER_JUSTIFY,
        "right": py_aep.ParagraphJustification.RIGHT_JUSTIFY}


def T(l): return l["ADBE Transform Group"]


def _finish(L, d):
    L.name = d["name"][:250]
    if d.get("opacity", 100) != 100: T(L)["ADBE Opacity"].value = d["opacity"]
    if not d.get("visible", True): L.enabled = False
    if d.get("blend", "NORMAL") not in ("NORMAL", "PASS_THROUGH"): print("   blend not applied:", d["name"], d["blend"])


def build(p, dec, name, fps=25.0, dur=10.0, folder=None, images="png", manifest="layers.json"):
    spec = json.load(open(f"{dec}/{manifest}"))
    parent = folder or p.root_folder
    comp = parent.add_comp(name, spec["width"], spec["height"], 1.0, dur, fps)
    for d in spec["layers"]:                       # bottom to top; each add lands on top
        if d["type"] == "shape":
            L = comp.add_shape()
            T(L)["ADBE Anchor Point"].value = [0, 0, 0]; T(L)["ADBE Position"].value = [0, 0, 0]
            root = L["ADBE Root Vectors Group"]
            for g in d["groups"]:
                vg = root.add_property("ADBE Vector Group")["ADBE Vectors Group"]
                for pth in g["paths"]:
                    sh = vg.add_property("ADBE Vector Shape - Group")
                    sh["ADBE Vector Shape"].value = Shape(vertices=pth["v"], in_tangents=pth["in"], out_tangents=pth["out"], closed=pth["closed"])
                fill = vg.add_property("ADBE Vector Graphic - Fill")
                fill["ADBE Vector Fill Color"].value = list(g["fill"]) + [1.0]
                fill["ADBE Vector Fill Rule"].value = 2 if g["rule"] == "evenodd" else 1
                if g.get("fill_opacity", 1) < 1: fill["ADBE Vector Fill Opacity"].value = g["fill_opacity"] * 100
            _finish(L, d)
        elif d["type"] == "text":
            L = comp.add_box_text(d["box"]["size"], d["text"]) if d.get("box") else comp.add_text(d["text"])
            prop = L["ADBE Text Properties"]["ADBE Text Document"]; doc = prop.value
            doc.font = d["font"]; doc.font_size = d["size"]; doc.tracking = d["tracking"]
            doc.fill_color = d["color"]; doc.apply_fill = True; doc.apply_stroke = False
            doc.justification = JUST[d["justify"]]
            if d["leading"] is None: doc.auto_leading = True
            else: doc.auto_leading = False; doc.leading = d["leading"]
            if d.get("horizontal_scale", 100) != 100: doc.horizontal_scale = d["horizontal_scale"] / 100
            if d.get("box"):
                w, h = d["box"]["size"]
                doc.box_text_pos = [-w / 2, -h / 2]
                tl = d["box"]["top_left"]; pos = [tl[0] + w / 2, tl[1] + h / 2]
            else:
                pos = d["anchor"]
            prop.value = doc
            T(L)["ADBE Position"].value = [pos[0], pos[1], 0]
            if d.get("rotation"): T(L)["ADBE Rotate Z"].value = d["rotation"]
            _finish(L, d)
        elif d["type"] == "image":
            if images == "png":
                from fix_png import fix_png_item
                foot = p.import_file(ImportOptions(os.path.abspath(f"{dec}/{d['png']}")))
                fix_png_item(foot)
            else:
                io_ = ImportOptions(os.path.abspath(f"{dec}/{d['psd']}")); io_.import_as = ImportAsType.COMP
                foot = p.import_file(io_).layers[0].source
            if folder is not None:
                try: foot.parent_folder = folder
                except Exception: pass
            L = comp.add(foot)
            w, h = d["size"]; tl, tr, br, bl = d["corners"]
            T(L)["ADBE Anchor Point"].value = [w / 2, h / 2, 0]
            T(L)["ADBE Position"].value = [sum(q[0] for q in d["corners"]) / 4, sum(q[1] for q in d["corners"]) / 4, 0]
            T(L)["ADBE Scale"].value = [math.dist(tl, tr) / w * 100, math.dist(tl, bl) / h * 100, 100]
            rot = math.degrees(math.atan2(tr[1] - tl[1], tr[0] - tl[0]))
            if abs(rot) > 1e-6: T(L)["ADBE Rotate Z"].value = rot
            _finish(L, d)
    return comp


if __name__ == "__main__":
    a = sys.argv[1:]; man = "layers.json"
    if "--manifest" in a: i = a.index("--manifest"); man = a[i + 1]; del a[i:i + 2]
    DEC, NAME, OUT = a[0], a[1], a[2]
    FPS = float(a[3]) if len(a) > 3 else 25.0
    DUR = float(a[4]) if len(a) > 4 else 10.0
    app = py_aep.new("26.0x67")
    comp = build(app.project, DEC, NAME, FPS, DUR, manifest=man)
    print("layers", len(comp.layers)); app.project.save(OUT); print("saved", OUT)
