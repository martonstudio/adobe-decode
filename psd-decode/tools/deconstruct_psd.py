# Deconstruct a (single-artboard) PSD into a folder AE or any other app can rebuild from:
#   REFERENCE_<name>.png  flattened reference frame (must exist before running: Photoshop's own render)
#   png/<layer>.png       raster layers at source resolution, with alpha
#   psd/<layer>.psd       one-layer PSD copy of each raster (AE route for images with alpha)
#   layers.json           bottom-to-top list: image / shape / text, all in document pixels
# Smart objects are opened up: .ai/.pdf -> vector paths, .psb -> recurse, .png/.jpg -> image.
# usage: uv run --with psd-tools --with pymupdf --with pillow deconstruct_psd.py in.psd out_dir
from collections import Counter
import io, json, math, os, re, sys
from collections import Counter
import pymupdf
from PIL import Image
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer

# Importable: bake_element.py reuses add_text() and common(); set OUT, and read/clear `layers` and `notes`.
SRC = OUT = None
layers, notes, used = [], [], set()


def safe(name):
    n = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")[:60] or "layer"
    base, i = n, 2
    while n in used: n = f"{base}_{i}"; i += 1
    used.add(n); return n


# ---- affine helpers: maps are functions (x, y) -> [X, Y] ----
def box_map(x0, y0, x1, y1, tb, outer):
    tl, tr, bl = (tb[0], tb[1]), (tb[2], tb[3]), (tb[6], tb[7])
    def f(x, y):
        u, v = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        return outer(tl[0] + u * (tr[0] - tl[0]) + v * (bl[0] - tl[0]), tl[1] + u * (tr[1] - tl[1]) + v * (bl[1] - tl[1]))
    return f


def ident(x, y): return [x, y]


def scale_of(f):
    a, b, c = f(0, 0), f(1000, 0), f(0, 1000)
    return math.dist(a, b) / 1000, math.dist(a, c) / 1000, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def corners(f, w, h): return [f(0, 0), f(w, 0), f(w, h), f(0, h)]


def common(l, path):
    return {"name": l.name, "path": path, "visible": bool(l.visible), "opacity": round(l.opacity / 255 * 100, 3),
            "blend": l.blend_mode.name}


# ---- images ----
def add_image(l, path, img, f, w, h):
    n = safe(l.name)
    img = img.convert("RGBA")
    img.save(f"{OUT}/png/{n}.png")
    psd = PSDImage.new("RGBA", img.size); psd.append(PixelLayer.frompil(img, psd, n[:31])); psd.save(f"{OUT}/psd/{n}.psd")
    d = common(l, path); d.update(type="image", png=f"png/{n}.png", psd=f"psd/{n}.psd", size=[img.width, img.height],
                                  corners=corners(f, w, h))
    layers.append(d)


# ---- vectors from pdf/ai ----
def pdf_shapes(l, path, data, tb, outer):
    pg = pymupdf.open(stream=data, filetype="pdf")[0]
    ab = pg.artbox
    f = box_map(ab.x0, ab.y0, ab.x1, ab.y1, tb, outer)
    runs, stroked = [], 0
    for dr in pg.get_drawings():
        if dr.get("fill") is None or dr.get("color") is not None and dr.get("width"):
            stroked += dr.get("color") is not None
        if dr.get("fill") is None: continue
        g = {"fill": [round(c, 5) for c in dr["fill"]], "fill_opacity": dr.get("fill_opacity") or 1.0,
             "rule": "evenodd" if dr.get("even_odd") else "nonzero", "paths": pdf_paths(dr, f)}
        if runs and runs[-1][0]["fill"] == g["fill"]: runs[-1].append(g)
        else: runs.append([g])
    if stroked: notes.append(f"{path}: {stroked} stroked paths not converted")
    for i, groups in enumerate(runs):
        d = common(l, path); d.update(type="shape", name=f"{l.name} {i + 1:02d}" if len(runs) > 1 else l.name, groups=groups)
        layers.append(d)


def pdf_paths(dr, f):
    subs, cur, last = [], None, None
    for it in dr["items"]:
        op = it[0]
        if op in ("re", "qu"):
            q = it[1].quad if op == "re" else it[1]
            pts = [f(p.x, p.y) for p in (q.ul, q.ur, q.lr, q.ll)]
            subs.append({"closed": True, "v": pts, "in": [[0, 0]] * 4, "out": [[0, 0]] * 4}); cur = last = None; continue
        p0 = it[1]
        if cur is None or last is None or abs(p0.x - last.x) > 1e-3 or abs(p0.y - last.y) > 1e-3:
            a = f(p0.x, p0.y); cur = {"closed": False, "v": [a], "in": [[0, 0]], "out": [[0, 0]]}; subs.append(cur)
        if op == "l":
            p1 = it[2]; cur["v"].append(f(p1.x, p1.y)); cur["in"].append([0, 0]); cur["out"].append([0, 0]); last = p1
        elif op == "c":
            c1, c2, p1 = it[2], it[3], it[4]
            a0 = cur["v"][-1]; C1 = f(c1.x, c1.y); C2 = f(c2.x, c2.y); P1 = f(p1.x, p1.y)
            cur["out"][-1] = [C1[0] - a0[0], C1[1] - a0[1]]
            cur["v"].append(P1); cur["in"].append([C2[0] - P1[0], C2[1] - P1[1]]); cur["out"].append([0, 0]); last = p1
    for s in subs:
        if dr.get("closePath") or s["closed"] or len(s["v"]) > 2 and math.dist(s["v"][0], s["v"][-1]) < 1e-3:
            s["closed"] = True
            if len(s["v"]) > 2 and math.dist(s["v"][0], s["v"][-1]) < 1e-3:
                s["in"][0] = s["in"][-1]; s["v"].pop(); s["in"].pop(); s["out"].pop()
    return subs


# ---- Photoshop shape layers (vector mask + solid fill) ----
def ps_shape(l, path, f, W, H):
    soco = l.tagged_blocks.get_data(b"SoCo")
    if soco is None or l.vector_mask is None: return False
    c = soco[b"Clr "]; rgb = [c[b"Rd  "] / 255, c[b"Grn "] / 255, c[b"Bl  "] / 255]
    paths = []
    for sp in l.vector_mask.paths:
        v, i_, o = [], [], []
        for k in sp:
            A = f(k.anchor[1] * W, k.anchor[0] * H); P = f(k.preceding[1] * W, k.preceding[0] * H); L = f(k.leaving[1] * W, k.leaving[0] * H)
            v.append(A); i_.append([P[0] - A[0], P[1] - A[1]]); o.append([L[0] - A[0], L[1] - A[1]])
        paths.append({"closed": bool(sp.is_closed()), "v": v, "in": i_, "out": o})
    d = common(l, path); d.update(type="shape", groups=[{"fill": rgb, "fill_opacity": 1.0, "rule": "nonzero", "paths": paths}])
    layers.append(d); return True


# ---- text ----
JUST = {0: "left", 1: "right", 2: "center"}


def text_runs(ed, rd, fonts, runs, base, text, sy):
    """Per-run character styles as [{start, end, ...}] in UTF-16 units of `text`; only attributes that differ from the first run
    are listed. Photoshop FontBaseline 1/2 = super/subscript, FontCaps 1/2 = small/all caps. Returns [] when no run differs."""
    n = len(text.encode("utf-16-le")) // 2
    out, pos = [], 0
    for ln, r in zip(ed["StyleRun"]["RunLengthArray"], runs):
        a, b = pos, min(pos + int(ln), n); pos += int(ln)
        if a >= b: continue
        sd = r["StyleSheet"]["StyleSheetData"]; e = {"start": a, "end": b}
        g = lambda k, dflt: sd.get(k, base.get(k, dflt))
        if g("Font", 0) != base.get("Font", 0): e["font"] = fonts[g("Font", 0)]
        if g("FontSize", 12) != base.get("FontSize", 12): e["size"] = round(g("FontSize", 12) * sy, 4)
        if g("Tracking", 0) != base.get("Tracking", 0): e["tracking"] = g("Tracking", 0)
        if g("BaselineShift", 0) != base.get("BaselineShift", 0): e["baseline_shift"] = round(g("BaselineShift", 0) * sy, 4)
        if g("FontBaseline", 0) != base.get("FontBaseline", 0): e["baseline"] = {0: "normal", 1: "super", 2: "sub"}.get(g("FontBaseline", 0), "normal")
        if g("FontCaps", 0) != base.get("FontCaps", 0): e["caps"] = {0: "normal", 1: "small", 2: "all"}.get(g("FontCaps", 0), "normal")
        c0 = base.get("FillColor", {"Values": [1, 0, 0, 0]})["Values"]; c = g("FillColor", None)
        c = c["Values"] if c else c0
        if list(c) != list(c0): e["color"] = [c[1], c[2], c[3]]
        out.append(e)
    return out if any(len(e) > 2 for e in out) else []


def add_text(l, path, f):
    ed, rd = l.engine_dict, l.resource_dict
    fonts = [plain(x["Name"]) for x in rd["FontSet"]]
    runs = ed["StyleRun"]["RunArray"]
    sd = runs[0]["StyleSheet"]["StyleSheetData"]
    xx, xy, yx, yy, tx, ty = l.transform
    tf = lambda x, y: f(xx * x + yx * y + tx, xy * x + yy * y + ty)
    sx, sy, rot = scale_of(tf)
    col = sd.get("FillColor", {"Values": [1, 0, 0, 0]})["Values"]
    shape = ed["Rendered"]["Shapes"]["Children"][0]
    para = ed["ParagraphRun"]["RunArray"][0]["ParagraphSheet"]["Properties"]
    d = common(l, path)
    d.update(type="text", text=str(l.text).rstrip("\r"), font=fonts[sd.get("Font", 0)], size=round(sd.get("FontSize", 12) * sy, 4),
             tracking=sd.get("Tracking", 0), leading=None if sd.get("AutoLeading", True) else round(sd.get("Leading", 0) * sy, 4),
             color=[col[1], col[2], col[3]], justify=JUST.get(para.get("Justification", 0), "left"),
             horizontal_scale=round(sx / sy * 100, 3) if abs(sx - sy) > 1e-6 else 100, rotation=round(rot, 4),
             anchor=tf(0, 0))
    if len(runs) > 1:
        r = text_runs(ed, rd, fonts, runs, sd, d["text"], sy)
        if r: d["runs"] = r
    if shape["ShapeType"] == 1:
        bb = shape["Cookie"]["Photoshop"]["BoxBounds"]   # [left, top, right, bottom] in text space
        d["box"] = {"top_left": tf(bb[0], bb[1]), "size": [(bb[2] - bb[0]) * sx, (bb[3] - bb[1]) * sy]}
    layers.append(d)


# ---- walk ----
def walk(group, f, W, H, path):
    for l in group:
        p = f"{path}/{l.name}"
        if l.kind == "group" or l.kind == "artboard":
            if len(l): walk(l, f, W, H, p)
            continue
        if l.kind == "type": add_text(l, p, f); continue
        if l.kind == "shape" and ps_shape(l, p, f, W, H): continue
        if l.kind == "smartobject":
            so = l.smart_object; tb = so.transform_box
            if so.filetype in (None, "pdf") and so.data[:4] == b"%PDF":
                pdf_shapes(l, p, so.data, tb, f); continue
            if so.filetype in ("8bpb", "8bps"):
                inner = PSDImage.open(io.BytesIO(so.data))
                walk(inner, box_map(0, 0, inner.width, inner.height, tb, f), inner.width, inner.height, p); continue
            try:
                img = Image.open(io.BytesIO(so.data)); img.load()
                g = box_map(0, 0, img.width, img.height, tb, f)
                add_image(l, p, img, g, img.width, img.height); continue
            except Exception as e:
                notes.append(f"{p}: smart object {so.filetype} not opened ({e}), rasterised")
        if l.has_effects(): notes.append(f"{p}: layer effects ignored")
        img = l.composite() if l.kind != "pixel" else l.topil()
        if img is None: notes.append(f"{p}: empty, skipped"); continue
        x0, y0 = l.bbox[0], l.bbox[1]
        add_image(l, p, img, lambda x, y: f(x + x0, y + y0), img.width, img.height)
        if l.kind not in ("pixel",): notes.append(f"{p}: {l.kind} rasterised")


def plain(o):
    """psd-tools typed values (String, Float, Integer, Bool) -> plain Python, keeping the type."""
    v = o.value if hasattr(o, "value") else o
    if isinstance(v, (bool, int, float, str)): return v
    if isinstance(v, bytes): return v.decode("utf-8", "replace")
    raise TypeError(type(o))


def main():
    global SRC, OUT
    SRC, OUT = sys.argv[1], sys.argv[2]
    os.makedirs(f"{OUT}/png", exist_ok=True); os.makedirs(f"{OUT}/psd", exist_ok=True)
    psd = PSDImage.open(SRC)
    for l in psd.descendants():
        if l.has_mask() or l.clipping or (l.has_effects() and any(e.enabled for e in l.effects)):
            notes.append(f"{l.name}: mask/clipping/effects present, not reproduced")
    walk(psd, ident, psd.width, psd.height, "")
    json.dump({"source": os.path.basename(SRC), "width": psd.width, "height": psd.height, "layers": layers, "notes": notes},
              open(f"{OUT}/layers.json", "w"), indent=1, default=plain)
    print(Counter(d["type"] for d in layers), "layers;", len(notes), "notes")
    for n in notes: print("  note:", n)


if __name__ == "__main__": main()
