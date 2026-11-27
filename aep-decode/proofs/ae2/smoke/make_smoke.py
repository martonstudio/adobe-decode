"""Smoke test for AE2: a tiny AE 2026 project made by py_aep. One 64x64 comp SMOKE_AE2, 1 s at 25 fps, a white solid
named 'ABCDE' whose Opacity is an expression reading the layer's own name length * 10 (expect 50 percent grey on black).
If the rendered pixel is about 50 percent, After Effects evaluated a value that py_aep wrote, read through an expression."""
import sys
import py_aep

out = sys.argv[1]
app = py_aep.new("26.0x67")
project = app.project
comp = project.root_folder.add_comp("SMOKE_AE2", 64, 64, 1.0, 1.0, 25.0)
solid = comp.add_solid([1.0, 1.0, 1.0], "ABCDE", 64, 64, 1.0)
op = next(p for p in solid.transform.properties if p.match_name == "ADBE Opacity")
op.expression = "thisLayer.name.length * 10"
project.save(out)
print("saved", out)
