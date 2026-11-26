# adobe-decode: instructions for agents

This repository holds rules and tools for working on Adobe project files (After Effects, Premiere, Photoshop) without the GUI, for motion designers and the agents they direct. Read the root rule file for your product first, then the product folder's `AGENTS.md` for technical reference.

Rules in these files record what was verified on specific software versions. Treat anything marked unverified as unverified, and say so in your own report.

## After Effects (.aep)
- Task: read, edit, relink, rebuild or render an .aep. Read [after-effects.md](after-effects.md), then [aep-decode/AGENTS.md](aep-decode/AGENTS.md).
- Tools are in `aep-decode/tools/`. The effect definitions are in `aep-decode/effects_seed/`.

## Premiere Pro (.prproj)
- Task: read or edit a .prproj, change levels, fades or audio effects, export through Media Encoder. Read [premiere.md](premiere.md), then [premiere-decode/AGENTS.md](premiere-decode/AGENTS.md).
- Tools are in `premiere-decode/tools/`.

## Photoshop (.psd)
- Task: turn a designer's PSD (artboards, smart objects) into assets for animation. Read [photoshop.md](photoshop.md), then [psd-decode/AGENTS.md](psd-decode/AGENTS.md).
- Tools are in `psd-decode/tools/`. The After Effects build step continues in after-effects.md.

## Folder layout and naming
- Job folders, version names, render names and review notes follow [studio-setup.md](studio-setup.md). It is one studio's example. If the human has different conventions, follow theirs.

## Habits that apply everywhere
- Never overwrite a human's project file. Save a new version.
- Do not claim a change works until you have run it and looked at the result.
- Ask before anything that is not in the task.
