"""Let py_aep add the effects it does not ship, from an effects seed project.

py_aep (0.20.0 and later) can add an effect in two ways: from its own baked
templates (the 344 effects that come with After Effects), or by cloning a
definition the project already stores in `LIST:EfdG` (any effect the project
has used). Effects in neither place cannot be added: the Cycore (CC) effects,
the expression controls, and whatever else is installed on the machine that
made the seed.

`load_seed(project, year)` reads the seed project of that After Effects year
(effects_seed/AllEffects_AE<year>.aep, every installed effect applied once)
and appends the definitions py_aep lacks to the project's in-memory
definition list. `add_property` then accepts them like effects the project
already uses. Effects py_aep ships are left to py_aep.

    import py_aep, effects_seed
    app = py_aep.parse("job.aep")
    effects_seed.load_seed(app.project, 2026)      # or a path to a seed .aep
    layer.effects.add_property("CC Toner")

Needs py_aep 0.20.0 or later. Uses the private `Project._effect_definitions()`.
"""

from __future__ import annotations

import os

import py_aep
from py_aep.data.builtin_effects import BUILTIN_EFFECTS

SEED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "effects_seed")


def seed_path(year: int) -> str:
    return os.path.join(SEED_DIR, f"AllEffects_AE{year}.aep")


def load_seed(project, seed: int | str) -> int:
    """Make the seed's effects that py_aep does not ship addable in `project`.

    `seed` is a year (2024-2027) or a path to a seed project. Returns how many
    definitions were added. Effects py_aep ships, and effects the project
    already holds, are skipped.
    """
    path = seed_path(seed) if isinstance(seed, int) else seed
    defs = project._effect_definitions()
    have = {d[0] for d in defs}
    extra = [
        d for d in py_aep.parse(path).project._effect_definitions()
        if d[0] not in BUILTIN_EFFECTS and d[0] not in have
    ]
    defs.extend(extra)
    return len(extra)
