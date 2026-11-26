# psd-decode

Take designer PSDs (artboards, smart objects) apart into a folder of PNGs plus a `layers.json` sidecar with vectors, text and placement, and rebuild them in After Effects as shape layers, editable text and PNG footage, checked against Photoshop's own render with a pixel diff.

- `tools/split_artboards.jsx`: Photoshop step, one layered PSD + reference PNG per artboard.
- `tools/deconstruct_psd.py`: PSD -> folder (`png/`, `layers.json`, notes on anything not reproduced).
- `tools/build_ae_from_decon.py`: folder -> AE comp (new project or inside an existing one).
- `tools/frame_diff.py`: reference vs render: PSNR, worst tiles, diff image.

Details, verified behaviour and known gaps: `AGENTS.md`.
