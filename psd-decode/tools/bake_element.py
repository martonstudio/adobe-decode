# Bake chosen PSD layers (groups, smart objects, type layers) into one PNG each, cropped to visible bounds,
# with masks, clipping, blend modes and layer effects applied by psd-tools' compositor.
# Output: <out>/baked/<name>.png and <out>/baked.json, same shape as layers.json (bottom-to-top, document pixels),
# so build_ae_from_decon.py builds it with --manifest baked.json.
#
# usage: uv run --with psd-tools --with pymupdf --with pillow python -I bake_element.py in.psd out_dir PATH [PATH ...]
#                                 [--spec spec.json] [--text PATH ...] [--stack stack.png]
#   PATH         layer path inside the artboard, e.g. ARTWORK/LIGHTS (an artboard-less PSD: from the root).
#                A name ending in "..." matches by prefix (Photoshop shortens long names).
#   --spec FILE  JSON: a list of paths, or {"bake": [paths], "text": [paths]}; combines with the CLI paths.
#   --text PATH  type layer written as an editable text entry (deconstruct_psd.add_text) instead of a PNG.
#                Other layer kinds listed here are baked.
#   --stack PNG  also write every entry stacked on the canvas, to check against the reference with frame_diff.py:
#                baked PNGs at their offsets, text entries as psd-tools' render of the source type layer
#                (the preview shows Photoshop's text, not After Effects' re-typeset text).
# Manifest entry (kind "baked"): type image, png, size [w,h], corners (document position of the crop),
#   offset [x,y], source path, opacity 100 (opacity is already in the pixels), blend NORMAL.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from psd_tools import PSDImage
import deconstruct_psd as dp


def find(root, path):
    """Layer at `path` below root; exact name first, then a name that starts with the text before a trailing '...'."""
    cur = root
    for part in path.strip("/").split("/"):
        kids = list(cur)
        hit = [k for k in kids if k.name == part] or ([k for k in kids if k.name.startswith(part[:-3])] if part.endswith("...") else [])
        if len(hit) != 1: raise SystemExit(f"{path}: {len(hit)} layers match '{part}' under '{cur.name}'")
        cur = hit[0]
    return cur


def bake(psd, l, W, H):
    img = l.composite(viewport=(0, 0, W, H))
    if img is None: return None
    img = img.convert("RGBA")
    box = img.getchannel("A").getbbox()
    return None if box is None else (img.crop(box), box[0], box[1])


def run(src, out, bake_paths, text_paths=(), stack=None):
    psd = PSDImage.open(src)
    root = psd[0] if len(psd) == 1 and psd[0].kind == "artboard" else psd
    W, H = psd.width, psd.height
    items = {}
    for kind, paths in (("bake", bake_paths), ("text", text_paths)):
        for p in paths: items[p] = (kind, find(root, p))
    order = {id(l): i for i, l in enumerate(psd.descendants())}
    os.makedirs(f"{out}/baked", exist_ok=True)
    dp.layers.clear(); dp.notes.clear(); dp.used.clear()
    text_src = {}  # id(manifest entry) -> source type layer, for the --stack preview
    for p, (kind, l) in sorted(items.items(), key=lambda kv: order[id(kv[1][1])]):
        if kind == "text":
            if l.kind != "type": raise SystemExit(f"{p}: not a type layer")
            n0 = len(dp.layers); dp.add_text(l, p, dp.ident)
            d = dp.layers[n0]; d["kind"] = "text"; text_src[id(d)] = l
            continue
        r = bake(psd, l, W, H)
        if r is None: dp.notes.append(f"{p}: empty, skipped"); continue
        img, x, y = r
        n = dp.safe(l.name)
        img.save(f"{out}/baked/{n}.png")
        w, h = img.size
        dp.layers.append({"name": l.name, "path": p, "visible": bool(l.visible), "opacity": 100, "blend": "NORMAL", "kind": "baked",
                          "type": "image", "png": f"baked/{n}.png", "size": [w, h], "offset": [x, y],
                          "corners": [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]})
        if l.kind == "type": dp.notes.append(f"{p}: type layer baked, text not editable")
    json.dump({"source": os.path.basename(src), "width": W, "height": H, "layers": dp.layers, "notes": dp.notes},
              open(f"{out}/baked.json", "w"), indent=1, default=dp.plain)
    if stack:
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        for d in dp.layers:
            if d["type"] == "image" and d["visible"]:
                canvas.alpha_composite(Image.open(f"{out}/{d['png']}"), tuple(d["offset"]))
            elif id(d) in text_src:
                r = bake(psd, text_src[id(d)], W, H)
                if r: canvas.alpha_composite(r[0], (r[1], r[2]))
        canvas.convert("RGB").save(stack)
    return dp.layers


if __name__ == "__main__":
    a = sys.argv[1:]
    src, out, rest = a[0], a[1], a[2:]
    bk, tx, st, mode, spec = [], [], None, "bake", None
    i = 0
    while i < len(rest):
        t = rest[i]
        if t == "--spec": spec = rest[i + 1]; i += 2
        elif t == "--stack": st = rest[i + 1]; i += 2
        elif t == "--text": mode = "text"; i += 1
        else: (tx if mode == "text" else bk).append(t); i += 1
    if spec:
        s = json.load(open(spec))
        if isinstance(s, list): s = {"bake": s}
        bk += s.get("bake", []); tx += s.get("text", [])
    ls = run(src, out, bk, tx, st)
    print(len(ls), "entries;", sum(d["type"] == "text" for d in ls), "text;", len(dp.notes), "notes")
    for n in dp.notes: print("  note:", n)
