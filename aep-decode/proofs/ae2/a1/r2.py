from upd import update
update({
"Project.bitsPerChannel": ("render", "run/ae2/a1/e2b.py, e2c.py: gray 0.4 through two Exposure adjustment layers (-12 then +12 stops) rendered 95 at 8 bits, 102 at 16 and 32 bits; gray 0.8 plus 0.8 in Add mode then -2 stops rendered 143 at 8 and 16 bits, 229 at 32 bits"),
"Project.linearBlending": ("render", "run/ae2/a1/e2.py, e2d.py: white at 50 percent over gray 0.5 rendered 192 with linear_blending False and 204 with True"),
"Project.linearizeWorkingSpace": ("render", "run/ae2/a1/e2d.py: gray 0.2 solid rendered 51 with False and 130 with True; colour (0.9, 0.3, 0.1) rendered 229,75,25 and 242,153,98"),
"Project.workingSpace": ("render", "run/ae2/a1/e2d.py, e2e.py: with linearize_working_space True the same probe (gray 0.4 through Exposure -6/+6) rendered 190 in space None, 187 in sRGB IEC61966-2.1, 173 in ProPhoto RGB; without linearize only 102 vs 98 (sRGB) vs 101 (ProPhoto)"),
"Project.workingGamma": ("render", "run/ae2/a1/e2d.py, e2e.py: with linearize_working_space True and space None, gamma 2.4 rendered 190 and gamma 2.2 rendered 187 (py_aep accepts only 2.2 or 2.4)"),
"Project.expressionEngine": ("render", "run/ae2/a1/e3.py: with javascript-1.0 the expressions using an arrow function, let, includes and padStart rendered 128, 77, 179, 128; with extendscript the same four fell back to the static 100 percent (255) and an ES3 expression stayed 153 in both"),
"Project.compensateForSceneReferredProfiles": ("not done: needs a look in the After Effects UI (left for the user)", "run/ae2/a1/e4_ui.aep: aerender rendered it and py_aep re-reads False; 12 renders (8, 16, 32 bits, linear blending or linearize on, working spaces ACEScg, ACES AP0, Rec.709 HLG, Rec.709 PQ, flag True vs False, e2e.py to e2g.py) gave identical pixels for True and False"),
"Project.gpuAccelType": ("not done: needs a look in the After Effects UI (left for the user)", "run/ae2/a1/e4_ui.aep: aerender opened and rendered it with SOFTWARE (1816), py_aep re-reads 1816; no expression reads it and the pixels are the same"),
"Project.footageTimecodeDisplayStartType": ("not done: needs a look in the After Effects UI (left for the user)", "run/ae2/a1/e4_ui.aep: aerender opened and rendered it with FTCS_START_0, py_aep re-reads 2213; no expression reads it"),
"Project.transparencyGridThumbnails": ("not done: needs a look in the After Effects UI (left for the user)", "run/ae2/a1/e4_ui.aep: aerender opened and rendered it with True, py_aep re-reads True; Project panel thumbnails only"),
"Project.xmpPacket": ("not done: needs a look in the After Effects UI (left for the user)", "run/ae2/a1/e4_ui.aep: aerender opened and rendered it with a dc:title packet, py_aep re-reads the xmpmeta element; File Info only"),
})
