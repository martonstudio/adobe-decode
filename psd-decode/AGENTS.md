# AGENTS.md — take designer PSDs apart without guessing

Read a PSD (artboards, smart objects, text, shape layers) directly and turn each artboard into a folder that any app can rebuild from: the reference frame, one PNG per raster layer, and `layers.json` with every vector path, text setting and placement. `tools/build_ae_from_decon.py` builds an After Effects comp from that folder (shape layers, editable text, PNG footage). Working rules for the user's jobs: `../photoshop.md`. After Effects file editing: `../aep-decode/` (`github.com/martonstudio/adobe-decode`, folder `aep-decode/`).

Run tools with uv: `uv run --with psd-tools --with pymupdf --with pillow python -I tools/deconstruct_psd.py in.psd out_dir`; the AE builder also needs `--with "py-aep @ git+https://github.com/forticheprod/aep_parser@e12a451c35bacd3f34a080090265f9370e66162b"` and `../aep-decode/tools/fix_png.py` (the builder finds it relative to its own location).

Labels: **verified** = rendered and diffed against Photoshop's frame; anything else says unverified.

## The deconstructed folder (one per artboard)
- `REFERENCE_<name>.png`: Photoshop's flattened render of the artboard, saved **before** anything is taken apart. Every check compares against it.
- `png/<layer>.png`: raster layers at full source resolution with alpha (embedded PNGs keep their original pixels, e.g. 5464x8192, not Photoshop's downsampled copy).
- `layers.json`: bottom-to-top list in document pixels. `image` (file, size, 4 corners), `shape` (groups of Bezier paths with fill colour and fill rule), `text` (string, PostScript font, size, tracking, leading, colour, justification, point anchor or box). Plus `notes` for anything not reproduced.

## Steps
1. Split artboards: `split_artboards.jsx` in Photoshop (Beta) via `osascript ... do javascript file`. Gives one layered PSD and one flattened PNG per artboard. Copy each PNG into its folder as `REFERENCE_<name>.png`.
2. Check fonts are installed by PostScript name (fontTools `name` id 6) before building; AE substitutes silently otherwise ("Project has missing fonts" in the aerender log).
3. `deconstruct_psd.py <artboard.psd> <folder>` (uv: psd-tools, pymupdf, pillow). Read its `notes` lines: each is something not reproduced.
4. Build the comp: `build_ae_from_decon.py <folder> <comp> <out.aep>` for a new project, or inside a job's project from an edit script: `from build_ae_from_decon import build; comp = build(project, folder, name, fps, dur, folder=<project folder item>)`. Images go in as the folder's PNGs (aep-decode `fix_png_item` runs on each), shapes and text as live layers.
4a. Job assets: copy the folder into the job's `01_ASSETS/PSD/DECON/<artboard>/` (original PSD in `01_ASSETS/PSD/`, split artboards in `01_ASSETS/PSD/ARTBOARDS/`, reference PNGs in `00_REF/FRAMING/`) **before** building, so footage points at the job folder. A project built from a Desktop folder needs every footage item repointed (`item.replace` + `fix_png_item`) after the move.
4b. Animated pieces that already exist in the AE project (a headline built from the same .ai): replace the static shape layers with that comp. When the comp is the .ai page size (AE's import of the .ai), place it with the same page-to-placement map: scale = transform-box width / ArtBox width (and height), anchor = comp centre, position = transform-box top-left + (comp centre - ArtBox origin) x scale. Rendered on a commercial job: the animated headline landed on the static one.
5. Render one frame with aerender to **TIFF** (`-OMtemplate "TIFF Sequence with Alpha"`), then `frame_diff.py REFERENCE.png render.tif diff.png`: PSNR, worst tiles, amplified diff image. Measure offsets per area with OpenCV `phaseCorrelate` before changing anything.

## Works (verified on a commercial job (multi-artboard layout PSD), 2026-11-26, AE 2027)
- psd-tools reads everything needed: artboards, smart objects (`smart_object.filetype`, `.data`, `.transform_box` = TL, TR, BR, BL corners in document pixels), type layers (`engine_dict`, `resource_dict`, `transform`), shape layers (`vector_mask.paths` knots in fractions of the canvas, `(y, x)` order; fill colour in tagged block `SoCo`).
- Embedded `.ai`/`.pdf` smart objects (filetype `None` or `pdf`, data starts `%PDF`): pymupdf `page.get_drawings()` gives every path, fill colour and fill rule. Map the PDF **ArtBox** onto the transform box with an affine map (handles non-uniform stretch). Placement came out within 0.35 px.
- Embedded `.psb` (filetype `8bpb`): open the bytes with psd-tools and recurse, composing the outer affine map. Buttons with text and shapes inside came out within 0.75 px.
- Embedded PNG/JPG: keep the original file; AE layer scale = corner distance / pixel size, position = centre of the corners.
- Text: font = `FontSet[StyleSheetData.Font].Name`; size = `FontSize` x the type layer's transform scale x any outer smart-object scale; colour `FillColor.Values` = `[A, R, G, B]` 0-1; justification 0 left, 1 right, 2 centre. Point text: AE position = the transform's translation (baseline anchor). Box text (`ShapeType` 1): `BoxBounds` = [left, top, right, bottom] in text space; AE `add_box_text(size)`, `box_text_pos = [-w/2, -h/2]`, position = box centre. A 3-line legal box wrapped at the same words as Photoshop.
- AE shape layers from paths: `add_shape()`, anchor and position 0; one vector group per PDF drawing with its paths (`Shape(vertices, in_tangents, out_tangents, closed)`, tangents relative to the vertex) and a Fill with `ADBE Vector Fill Rule` 1 nonzero / 2 even-odd taken from the PDF. Holes come out right without any path maths. Consecutive drawings of the same colour share one shape layer (keeps stacking, cuts layer count).
- Layer order: psd-tools iterates bottom to top; each `comp.add` lands on top, so add in that order.
- Result on OLV: every area within 1 px, colours within 3 levels, PSNR 28.6 dB; the rest is edge anti-aliasing and photos scaled by AE from full resolution.

- Changing the layout after a review (a character removed, the others re-laid): measure each image's **visible** bounds from its PNG alpha, mapped through its corners, not its placement box (art has transparent margins). Before moving a layer, check what it was covering: on a commercial job a character hid the flat left edge of a button, and moving it left exposed it. Scale toward the free space about the edge that does the covering.
- 1920x1920 shot comps in a 1920x1080 edit: comp layer at position 960,540 = centre crop; aerender renders the whole master, including layered Illustrator footage, after the Illustrator layer restore.

## Doesn't work, or needs care
- psd-tools values are typed objects (`String`, `Float`, `Integer`). Convert with `.value`: `str()` wraps names in quotes (AE then can't find `'BrandFont-Bold'`), `int()` first turns 0.176 into 0 (grey text came out black).
- In artboard documents Photoshop's crop coordinates have a different origin from psd-tools' (12,769 px off on a multi-artboard layout PSD). Crop with the `artboardRect` Photoshop reports for the layer; the first split produced blank PNGs.
- psd-tools can't write smart objects into a new PSD; splitting artboards needs Photoshop. A 450 MB, 9-artboard PSD takes about a minute and opens windows on screen.
- Rebuilding smart objects as Photoshop shape layers inside Photoshop was dropped: the folder + AE route is simpler and portable.
- `smart_object.warp` is always truthy; warps are not detected. A warped smart object would show up only in the diff.
- Diff renders through ProRes 422 add edge noise everywhere (half-resolution colour) and shift levels; always diff a TIFF render.
- Not handled yet (the deconstructor lists them in `notes`): layer effects, masks, clipping, blend modes, stroked paths in `.ai` (one artboard of a commercial job has 14), gradients in `.ai`, text with more than one style run (only the first run is applied), smart filters.
- `split_artboards.jsx` in `tools/` was generalised (finds artboards itself, prefix and paths at the top) after the tested run; the generalised version has not been run yet.
