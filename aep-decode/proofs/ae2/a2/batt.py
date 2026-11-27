import sys; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
out = sys.argv[1]
a, p = newproj()
src = p.root_folder.add_comp("SRC", 64, 64, 1.0, 1.0, 25.0)
L = src.add_solid([1,1,1], "L", 64, 64, 1.0)
L.comment = "hello"; L.shy = True; L.locked = True; L.solo = True; L.label = py_aep.Label(5)
src.draft3d = True; src.drop_frame = True; src.hide_shy_layers = True; src.motion_blur = True
src.preserve_nested_frame_rate = True; src.preserve_nested_resolution = True
lnames = "comment shy locked solo label autoOrient adjustmentLayer blendingMode enabled active audioActive hasVideo quality samplingQuality threeDLayer collapseTransformation effectsActive environmentLayer motionBlur preserveTransparency timeRemapEnabled guideLayer frameBlending trackMatteType isTrackMatte hasTrackMatte threeDPerChar".split()
cnames = "bgColor draft3d dropFrame hideShyLayers motionBlur renderer preserveNestedFrameRate preserveNestedResolution workAreaStart workAreaDuration shutterAngle shutterPhase motionBlurSamplesPerFrame motionBlurAdaptiveSampleLimit displayStartTime displayStartFrame frameDuration resolutionFactor frameBlending counters motionGraphicsTemplateName comment".split()
pr = p.root_folder.add_comp("PROBE", 160, 160, 1.0, 1.0, 25.0)
items = [("L", n) for n in lnames] + [("C", n) for n in cnames]
enc = "typeof v==='undefined' ? 0 : (typeof v==='boolean' ? (v?100:50) : 75)"
for i, (k, n) in enumerate(items):
    s = pr.add_solid([1,1,1], f"p{i}", 16, 16, 1.0)
    prop(s, "ADBE Position").value = [(i%10)*16+8, (i//10)*16+8, 0]
    tgt = 'comp("SRC").layer("L")' if k == "L" else 'comp("SRC")'
    opacity(s).expression = f"var v; try{{ v = {tgt}.{n}; }}catch(e){{ v = undefined; }} {enc}"
p.save(out)
print(items)
