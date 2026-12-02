<!-- Generated from the studio's shared knowledge base (studio.md); edit the source, not this copy. -->
# One studio's example setup

These are the conventions of one small motion studio. They are choices, not facts about Adobe software: adapt them to yours. The rule files ([after-effects.md](after-effects.md), [premiere.md](premiere.md), [photoshop.md](photoshop.md)) link here wherever they rely on one of them. If you change a convention, change it here and tell the agent. Rules that came from a specific job cite its job file, ``.

## Job folder layout
- `00_REF`: comments, transcripts, briefs, scripts. Subfolders in use: `00_REF/INBOX/<date>/` (dropped files), `00_REF/FRAMING/` (reference PNGs), `00_REF/Review/` (comment Markdown files and frame drawings), `00_REF/LOGS/` (footage logs).
- `01_ASSETS`: footage, media, renders used as footage, reference videos, decoded Adobe folders (`01_ASSETS/<KIND>/DECON/<name>/`), and Surface bakes and proxies (`01_ASSETS/SURFACE_BAKES/`).
- `02_PROJECT`: .aep / .prproj files, auto-saves, Surface project files (`.surface.json`), the Surface working copy and op log (`02_PROJECT/00_WORK/`), and `.aep` files for designer handover.
- `03_EXPORT`: renders and reviews (drafts, masters, AE finals, test renders).
- Every folder has a `00_OLD`. Superseded files move to the nearest `00_OLD` (never overwritten). Nothing is ever deleted: only the human deletes, unless they explicitly ask the agent to (and, in Surface, Settings allow it).
- Everything for a job stays inside the job folder: test projects, test renders, contact sheets and scripts. Nothing references another job's files, and nothing reads or writes outside the open job folder.
- Project-specific facts (paths, offsets, levels, template quirks) go in the job's own `PLAN.md`, not in the general rule files.

## Project versions
- File name: `<Job>_V0NN.aep` (or `.prproj`, or `.surface.json`) for the agent's saves. If an author is wanted in the name, use the user's initials: `<Job>_<initials>_V0NN.aep`. No AI or tool tag in the name. Versions stay distinct by number.
- The agent never overwrites a file: it saves the next `V0NN` and moves the superseded version to `02_PROJECT/00_OLD`. In Surface, `save_version` does both.
- Before building, check who saved the newest version: the job's version record (`<Job>.surface.json` manifest; names carry no author tag) says whether it was the agent, the user in Adobe, or another session. Before building on a newer version the agent did not make, read its change list or ask the user what changed (the user, 2026-12-02).
- The author tag belongs to the project file name only. Comp, layer, sequence, bin and render names never carry it.
- Scripts that edit a user-saved project: one `edit_v0NN.py` per version, in `00_REF/AE_TOOLS` (After Effects) or `00_REF/PRPROJ_TOOLS` (Premiere).

## Renders
- Renders go to `03_EXPORT`, one `aerender` at a time.
- Render name: `<Job>_<comp>_V0NN.<ext>`, for example `Job_MASTER_16x9_V021.mov`. V0NN is the version of the project file the render came from.
- When a new render replaces an older one for the same comp and version or type, move the previous render to `03_EXPORT/00_OLD` in the same step.
- Test renders and contact sheets also go in `03_EXPORT`.
- Client review files are H.264 (`.mp4`, set by the user, 2026-12-01); ProRes is the working and master format.
- No cloud-storage copies or share links unless asked for that delivery.

## Review comments
- Review comments from a reviewer or review page are kept as Markdown in `00_REF/Review/<stack>.md`, with frame PNGs and voice recordings in `00_REF/Review/<stack>/`.
- Frame.io comment pulls: `00_REF/FRAMEIO_COMMENTS_<round>_<date>.md`, then one comp marker per comment (see [after-effects.md](after-effects.md)).
- Check `00_REF/Review/` before starting work; another session or reviewer may have added notes.
- After a review round, report every note's outcome (done, still open, rejected, or conflict with reason). Never drop a note silently.

## Colour labels in After Effects
- One colour per shot. Audio layers sea foam (label 7); controls, rigs and guide nulls sandstone (label 15). This is the studio's own scheme.

## PSD assets
- Original PSD in `01_ASSETS/PSD/`.
- Split artboards in `01_ASSETS/PSD/ARTBOARDS/`.
- One deconstructed folder per artboard in `01_ASSETS/PSD/DECON/<artboard>/`.
- Reference PNGs also in `00_REF/FRAMING/`, for framing.

## Working with several agents or sessions
- Another agent session may answer review comments and save its own versions. Check `02_PROJECT` and `00_REF/Review/` before building on anything.

## Video jobs
- Edit .aep files directly with `py_aep`. Read [after-effects.md](after-effects.md) first (working rules, what a cleanup means, what works); technical reference in [aep-decode/AGENTS.md](aep-decode/AGENTS.md). Premiere: read [premiere.md](premiere.md) first; its MCP server is off by default and is added only when the user asks (steps in that file).

## Surface jobs: how we work (set by the user, 2026-12-01)
- **Working format is ProRes LT; assets with an alpha channel are ProRes 4444.** Compressed camera files (iPhone HEVC/H.264, MP4) stay as originals in `01_ASSETS/FOOTAGE/` and are not edited. On intake each clip is converted to `01_ASSETS/FOOTAGE_PRORES/<shot>/<name>.mov`: ProRes LT (422, 10 bit) at native resolution, constant frame rate (conformed from the phone's variable rate), Rec.709 tags and PCM 48 kHz audio. Edits, comps and exports use the ProRes copies.
- **Build in Surface first.** Animation and edits are made in the Surface project (Remotion plays and renders it). After Effects and Premiere are hand-over formats: the app saves an `.aep` or `.prproj` when the user takes a job over, and the user adjusts it there and hands it back, and Surface reads the changes in as a new version. The agent works on those files directly and does not open After Effects or Premiere.
- **Preview renders use the renderer of the job's working format:** Remotion for a Surface project, aerender for an After Effects project, Media Encoder for a Premiere project. Finals of a Premiere job, including the sound mix, are rendered by Premiere/Media Encoder.
- **Interim files stay out of the job.** Bakes, extracted layers and caches live in `~/Documents/Surface/<job key>/`; the job folder holds only what people share. Draft and final renders go to `03_EXPORT`.
- **Stay inside the job folder.** No searches of the disk or other folders; ask the user when something is missing.
- **Opening a job is proactive.** Look at the folder, say in a few lines where the job stands, open or build the project, ask at most three questions the files cannot answer.
- **Footage intake before cutting:** pull footage from the links in the brief or shot list, file it by shot (`<NN>_<SHOT NAME>`), transcribe the clips with per-word timestamps from the start (local whisper with DTW alignment; plain whisper timings drift by seconds), then log and edit as in "How we edit" below.
- **Review comments:** Frame.io links (also inside Slack screenshots) are pulled into the notes; then the agent asks the user whether to act on them. A reviewer's question is a question, not an instruction.
- **Designs:** Figma links are prepared like PSDs (layers and PNGs, through the user's Figma token); without access, ask for a PDF export of the frames.

## How we edit (set by the user, 2026-12-01)
The full brief for editing agents is editing.md (method, cutting rules, sound, review notes, viewer checks); the points below are its core.
The way television was edited before non-linear editing: review the footage, make notes with timecodes, write the edit on paper (action, timecode), hand it to an editor who punches in the numbers, assembles, then refines. The agent does the logging, the paper edit and the rough assembly; refining is the editor's work.
1. **Log the footage.** Look at every clip in sequence: a reference frame every second with its timecode, and a description per moment ("00:01 lift doors closed, 00:02 the character steps out"). Dialogue lines get their timecodes from the transcript. The log is written per clip in `00_REF/LOGS/`.
2. **Paper edit.** The edit follows the script and shot list (set by the user, 2026-12-01); idea or treatment pages are background, not structure. From the script and the logs, write the edit as a list: action or line, clip, TC in, TC out, note (`00_REF/PAPER_EDIT_V0NN.md`). Dialogue is a straightforward dialogue edit, not too tight: about half a second before and after each line. The rest is b-roll, reactions and cutaways chosen from the log.
3. **Rough assembly** in Surface from the paper edit, as written. The user reads the paper edit and can change it before or after assembly.
- **Every edit keeps its paper edit.** Each cut version has a matching `PAPER_EDIT_V0NN.md`: an edit decision list with a description of what happens on frame for every event. Agents read it to know what is in the cut and why, so it is updated whenever the cut changes.

## Music analysis (set by the user, 2026-12-01)
- Tempo, first beat and downbeats come from the studio's own analyser, Holy DJ's `analyse_tool` (`~/Dropbox/00_LIVEPROJECTS/069_DJ_APP/core/build/analyse_tool <file>`), where it does better than librosa. On a commercial job it gave 118.000 bpm with the first beat at 0.449 s; librosa gave 117.45 bpm, which put loop points 50 ms off the downbeat.
- librosa is for what `analyse_tool` does not measure, such as comparing how two passages sound (chroma, timbre) when choosing a loop.
- Loops and edits on music land on bar lines from the `analyse_tool` grid.
