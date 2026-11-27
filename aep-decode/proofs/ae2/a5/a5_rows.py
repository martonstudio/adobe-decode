import sys
f=sys.argv[1]
lines=open(f,encoding="utf8").read().split("\n")
R={
"RenderQueueItem.logType":("not done: needs a look in the After Effects UI (left for the user)","a5_v3.aep and a5_v4.aep rendered by aerender (no -comp); py_aep re-reads the value (ERRORS_AND_PER_FRAME_INFO) after parse, but the aerender log block is the same 962 bytes for ERRORS_ONLY, ERRORS_AND_SETTINGS and ERRORS_AND_PER_FRAME_INFO; aerender always writes the full log, so only the render queue panel shows the setting"),
"RenderQueueItem.render":("render","a5_v3.aep: item with render=False produced 0 files while the 13 queued items rendered (aerender with no -comp)"),
"RenderQueueItem.skipFrames":("changes nothing: After Effects does not store it","a5_v3.aep: skip_frames=1 on a 10-frame item still wrote 10 of 10 frames; a5_v5.aep: H.264 movie with skip_frames=1 has the same size, 10 frames and 25 fps as the control; py_aep's own note says After Effects reads 0 for every item it opens"),
"RenderQueueItem.timeSpanDuration":("render","a5_v3.aep: start 0.4 s, duration 0.8 s on a 2 s 25 fps comp wrote 20 frames numbered 10 to 29 (a probe layer with Opacity `time*50` measured 51 on frame 10 and 148 on frame 29 = 20 % and 58 %); the aerender log says Duration 0:00:00:20"),
"RenderQueueItem.timeSpanStart":("render","a5_v3.aep: start 0.4 s wrote frames from number 10 (opacity probe 51 = 20 %; control items starting at 0 measured 0); the aerender log says Start 0:00:00:10"),
"RenderQueueItem.applyTemplate":("render","a5_v4.aep with the AE 2026.5 prefs files copied into the work folder and passed as ae_preferences_dir: 'Draft Settings' rendered 32 x 32 (control 64 x 64) and the log says Render Settings: Draft Settings, Quality: Draft, Resolution: Half; templates still live in the machine's AE preferences, not the .aep (aep-decode/AGENTS.md:28,How a project is put together)"),
"RenderQueueItem.duplicate":("render","a5_v3.aep: the duplicate of an item (start 0.4 s, duration 0.8 s), given its own output folder, wrote 20 frames numbered 10 to 29 like the original"),
"RenderQueueItem.remove":("render","a5_v3.aep: an item built the same way as the others and then removed wrote nothing (its output folder stayed empty) while the others rendered"),
"RenderQueueItem.setSetting":("render","a5_v3.aep: settings['Resolution'] = [2, 2] rendered 32 x 32 (control 64 x 64); the log says Resolution: Half. The value is an [x, y] pair of divisors, not a name"),
"RenderQueueItem.setSettings":("render","a5_v3.aep: settings = {'Resolution': [3, 3]} rendered 22 x 22 (log: Resolution: Third)"),
"OutputModule.file":("render","a5_v3.aep: file set to a folder plus f_[#####].tif wrote the frames there (aerender with no -comp). Only a backslash path worked (drive letter, backslashes); the same path with forward slashes failed with 'The directory originally specified ... no longer exists' and error 6662, and the output folder has to exist already. This corrects after-effects.md:124: py_aep items have an output path once file is set"),
"OutputModule.includeSourceXMP":("render","a5_v5.aep: comp with a PNG that carries an XMP packet, H.264 module, include_source_xmp True vs False: the True output's XMP gained xmpMM:Ingredients and xmpMM:Pantry naming the source file (False: neither); same size and frames. A TIFF sequence (the default format) showed no difference"),
"OutputModule.postRenderAction":("render","a5_v3.aep: post_render_action = IMPORT; the aerender log line for that item reads 'Post-Render Action: Import' (all other items 'None'); the file output is unchanged. Whether After Effects imports the render is an action of the running application and was not looked at"),
"OutputModule.applyTemplate":("render","a5_v5.aep with the AE prefs files copied in: 'Photoshop' wrote f_00000.psd, 'Alpha Only' wrote an .avi, 'H.264 - Match Render Settings - 15 Mbps' wrote an .mp4 (ffprobe h264); the template replaces the output path, so set file after applying. py_aep also set a Crop of 1 to 2 px on the module after applying (final width 61 to 63 instead of 64); templates live in the machine's AE preferences, not the .aep (aep-decode/AGENTS.md:28,How a project is put together)"),
"OutputModule.remove":("render","a5_v3.aep: a second module with its own folder was added and removed: that folder stayed empty while the first module's folder got its frame"),
"OutputModule.setSetting":("render","a5_v3.aep: settings['Crop'] = True, 'Crop Top' 8, 'Crop Left' 4 rendered 60 x 56 (ffprobe; control 64 x 64); 'Use Comp Frame Number' False with 'Starting #' 100 numbered the frames f_00100 and f_00101"),
"OutputModule.setSettings":("render","a5_v3.aep: settings = {'Crop': True, 'Crop Bottom': 16} rendered 64 x 48 (ffprobe)"),
}
n=0
for i,l in enumerate(lines):
    if not l.startswith("| ") or not l.endswith(" unverified |") and " | unverified | " not in l: continue
    c=[x.strip() for x in l.strip("|").split(" | ")]
    if c[0] in R and c[3]=="unverified":
        st,pr=R[c[0]]; lines[i]="| "+" | ".join(c[:3]+[st,pr])+" |"; n+=1
open(f,"w",encoding="utf8").write("\n".join(lines)); print(n)
