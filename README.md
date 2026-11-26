# adobe-decode

Instructions and tools for working on Adobe project files (After Effects, Premiere Pro, Photoshop) without opening the app: reading and editing the files directly, then rendering.

## Who it is for
Motion designers and editors who direct an AI coding agent to do repetitive or large project edits, and the agents themselves. You do not need to read the code. You need to know which rules the agent should follow.

## What is inside
- `AGENTS.md`: short router for an agent. Which file to read for which task.
- `after-effects.md`: working rules for After Effects jobs: what to do, what works, what breaks.
- `premiere.md`: working rules and .prproj format notes for Premiere jobs.
- `photoshop.md`: working rules for turning designer PSDs into assets for animation.
- `studio-setup.md`: one studio's example conventions (folders, version names, render names, review notes). Adapt it to yours.
- `aep-decode/`: technical reference and tools for editing .aep files with `py_aep`.
- `premiere-decode/`: .prproj format notes and tools.
- `psd-decode/`: PSD deconstruction tools.
- `VERSION`, `LICENSE`: version number and MIT license.

## How an agent should use it
Point the agent at `AGENTS.md`. For example: "Read AGENTS.md in this repo, then do the task for the After Effects project in this folder." The agent then reads the rule file for the product, then the technical reference in that product's folder.

## What the rules are based on
The rules come from real jobs and record what was verified on specific software versions, with dates (for example After Effects 2024 to 2027, Premiere Pro 26.5.3). Items marked unverified were not tested. Another version may behave differently, so check before relying on a rule.
