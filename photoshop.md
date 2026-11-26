# Photoshop: preparing designer PSDs for animation

Working rules for turning art-director PSDs (artboards, smart objects) into something easy to animate. Technical reference, tools and what's verified: [psd-decode/AGENTS.md](psd-decode/AGENTS.md); read it before any PSD work. AE side of the build: [after-effects.md](after-effects.md) and [aep-decode/AGENTS.md](aep-decode/AGENTS.md).

## What the user wants
- Smart objects are deconstructed: what can stay vector stays vector (shape layers), text stays editable, raster becomes plain images with alpha. No precomps where avoidable.
- The result must look identical to the art director's frame, and that is proven with a pixel diff, never assumed.
- No driving Photoshop and guessing. Read the PSD file directly and compute the result. Photoshop is used only for the steps that can't be done without it (splitting artboards) and as a reference render.
- Output is a folder, not a new PSD, so the same assets can go into AE or other software.
- Save the reference frame (Photoshop's flattened render of the artboard) into the folder **before** anything is taken apart.

## In a job
- Where the original PSD, split artboards, deconstructed folders and reference PNGs go: see studio-setup.md ("PSD assets"). Copy them there before building the AE comp, so footage points at the job folder from the start.
- The AE build goes into the job's project as the next `_claude_V0NN`, through an edit script (see studio-setup.md), followed by the Illustrator layer restore where the job's plan file requires it.
- Check fonts are installed (by PostScript name) before building; AE substitutes silently.
- After a review changes the layout, re-check against the reference frame or the reviewer's note, and render a frame before reporting.
