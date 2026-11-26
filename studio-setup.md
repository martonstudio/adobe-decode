# One studio's example setup

These are the conventions of one small motion studio. They are choices, not facts about Adobe software: adapt them to yours. The rule files ([after-effects.md](after-effects.md), [premiere.md](premiere.md), [photoshop.md](photoshop.md)) link here wherever they rely on one of them. If you change a convention, change it here and tell the agent.

## Job folder layout
- `00_REF`: comments, transcripts, briefs, scripts.
- `01_ASSETS`: footage, renders used as footage, reference videos.
- `02_PROJECT`: .aep / .prproj files and auto-saves.
- `03_EXPORT`: renders and reviews.
- Every folder has a `00_OLD`. Superseded files move there. Only the human deletes, unless they ask the agent to.
- Everything for a job stays inside the job folder: test projects, test renders, contact sheets and scripts. Nothing references another job's files.
- Project-specific facts (paths, offsets, levels, template quirks) go in the job's own `PLAN.md`, not in the general rule files.

## Project versions
- File name: `<Job>_<name or initials>_V0NN.aep` (or `.prproj`).
- The agent saves as `_claude_V0NN`, never overwrites a file, and moves the superseded version to `02_PROJECT/00_OLD`.
- Before building, list `02_PROJECT`. If a newer version exists under another person's or agent's name, ask what they changed before building on it.
- The author tag belongs to the project file name only. Comp, layer, sequence, bin and render names never carry it.
- Scripts that edit a user-saved project: one `edit_v0NN.py` per version, in `00_REF/AE_TOOLS` (After Effects) or `00_REF/PRPROJ_TOOLS` (Premiere).

## Renders
- Renders go to `03_EXPORT`, one `aerender` at a time.
- Render name: `<Job>_<comp>_V0NN.<ext>`, for example `Job_MASTER_16x9_V021.mov`. V0NN is the version of the project file the render came from.
- When a new render replaces an older one, move the previous render to `03_EXPORT/00_OLD` in the same step.
- Test renders and contact sheets also go in `03_EXPORT`.
- No cloud-storage copies or share links unless asked for that delivery.

## Review comments
- Review comments from a reviewer or review page are kept as Markdown in `00_REF/Review/<stack>.md`.
- Frame.io comment pulls: `00_REF/FRAMEIO_COMMENTS_<round>_<date>.md`, then one comp marker per comment (see after-effects.md).

## Colour labels in After Effects
- One colour per shot. Audio layers sea foam (label 7); controls, rigs and guide nulls sandstone (label 15). This is the studio's own scheme.

## PSD assets
- Original PSD in `01_ASSETS/PSD/`.
- Split artboards in `01_ASSETS/PSD/ARTBOARDS/`.
- One deconstructed folder per artboard in `01_ASSETS/PSD/DECON/<artboard>/`.
- Reference PNGs also in `00_REF/FRAMING/`, for framing.

## Working with several agents or sessions
- Another agent session may answer review comments and save its own versions. Check `02_PROJECT` and `00_REF/Review/` before building on anything.
