from upd import update
P="run/ae2/a1/e1.py (display settings read by timeToCurrentFormat(1.48, 25), rendered by aerender 2026"
update({
"Project.timeDisplayType": ("render", P+"): TIMECODE gives the text 00:00:01:1x, FRAMES gives 00037)"),
"Project.framesCountType": ("render", P+"): FC_START_0 gives frame text 00037, FC_START_1 gives 00038; aerender also shifts -s by one (frame 0 is outside the comp)"),
"Project.displayStartFrame": ("render", P+"): 1 gives frame text 00038 and sets frames_count_type to START_1 (they are the same stored field), 0 gives 00037; only 0 or 1 accepted)"),
"Project.framesUseFeetFrames": ("render", P+"): True gives the text 0002+05, False gives 00037)"),
"Project.feetFramesFilmType": ("not done: needs a look in the After Effects UI (left for the user)", "run/ae2/a1/e1_feet16.aep: aerender opened and rendered it, py_aep re-reads MM16 (2412) against MM35 (2413); timeToCurrentFormat(1.48, 25) gave 0002+05 for both, so no expression reads it"),
"Project.footageTimecodeDisplayStartType": ("not done: needs a look in the After Effects UI (left for the user)", "display of footage timecode in the Project and Footage panels; no expression reads it; py_aep re-reads the written value (run/ae2/a1/e1.py family)"),
"Project.transparencyGridThumbnails": ("not done: needs a look in the After Effects UI (left for the user)", "thumbnails in the Project panel only; no expression reads it and no render changes; py_aep re-reads the written value"),
"Project.xmpPacket": ("not done: needs a look in the After Effects UI (left for the user)", "File Info metadata; no expression reads it and no render changes; py_aep re-reads the written value"),
})
