# c7_graphics_captions: text, shapes, Motion Graphics templates, captions, graphics white

Premiere Pro 26.5.3 on Windows, driven through ppro_mcp.py; files compared with `prproj_compare.py --ignore-view`.
Tool: `tools/c7_graphics_captions.py` (needs `tools/c7_fbtext.py`). Fixtures and logs: `tests/c7_graphics_captions/`.
Statuses: `render` = Premiere opened the written file and an exported frame showed the change; `survives save` = Premiere opened it
and re-saved it with the content intact; `readback` = an MCP read tool reported the value; `unverified` = written only.

## Blocking assumption: can the content of a text graphic be changed by file? YES
- A Premiere text graphic is a `VideoClipTrackItem` whose component chain holds an `AE.ADBE Text` component. The text and its style
  sit in ONE base64 blob (`ArbVideoComponentParam` "Source Text", `<StartKeyframeValue>`), not in plain XML.
- Two blob formats exist and Premiere reads BOTH (render-verified):
  1. FlatBuffers (what Premiere writes when it makes or edits a graphic): u64 byteLength (= blob length - 12), u32 0x11223344, then a
     FlatBuffer starting at byte 12. Text and font name are length-prefixed strings in it.
  2. JSON (what stock .mogrt files carry): u32 byteLength, u32 0, UTF-16LE JSON `{"mTextParam":{...,"mStyleSheet":{...}}}`. Premiere
     reads it from a .prproj, renders it, and on save keeps it as JSON (hash re-keyed, data unchanged: 2110 bytes before and after).
- Not guarded by a hash: `BinaryHash` is a key (random 12 bytes + 4 byte tail = decoded length + 12, as for audio blobs, see
  premiere-decode/AGENTS.md "Hash rule"); the content is not checked. Edited blob under a NEW random key on its own carrier: accepted.
  Same-length edit under the OLD key (w1_bravo): accepted. The Source Text blob is a carrier on its own param (no shared references).
- Proof: `w1_bravo.prproj` ("Alpha" -> "Bravo", same length, old key): frame shows Bravo. `w2_json.prproj` (JSON blob, text "Charlie Long
  Text", size 150, fill 255): frame shows blue text at that size. `x5.prproj` (FlatBuffer, longer text "Bravo Charlie Delta"): frame shows it.
- Readback by MCP is NOT possible for text: `get_mogrt_component` answers "Premiere-authored graphic: no MOGRT parameter component, Source
  Text not exposed"; its components list is Opacity, Motion, Vector Motion, Text. So text proof = exported frame (`export_frame`, PNG with alpha).

## Objects and fields

### Text graphic (clone of `t_alpha.prproj`, made by add_title)
| Object (ClassID, Version) | Fields that matter |
|---|---|
| `VideoClipTrackItem` (368b0406-29e3-4923-9fcd-094fbf9a1089, v8) | `ClipTrackItem/ComponentOwner/Components` -> VideoComponentChain; `TrackItem/Node/Properties` `BE.RushInspectorPanel.MogrtIdentifier` and `BE.Mogrt.LicenseID` (= template capsuleID, informational); `TrackItem/Node/ID` = Project `NextID` counter (bump it); `Start`/`End` timeline ticks (254016000000/s; Start omitted = 0); `SubClip`; `FrameRect` sequence size; `PixelAspectRatio`; `ToneMapSettings` |
| `VideoComponentChain` (0970e08a-f58f-4108-b29a-1a717b8e12e2, v3) | `DefaultMotion`/`DefaultOpacity` true with component ids; Components list: Opacity, Motion, then Text (and Shape) components |
| `VideoFilterComponent` (d10da199-beea-4dd1-b941-ed3a78766d50, v9) | `MatchName` `AE.ADBE Text` or `AE.ADBE Shape`; `DisplayName` Text/Shape; `InstanceName` (Premiere writes the text itself); 22 Params for Text, 18 for Shape; `PremiereFilterPrivateData` (1 byte, carrier) |
| `ArbVideoComponentParam` (313e54d4-6903-49ad-b0bf-8262cdd10f4e, v3) | Name "Source Text" / "Path" / "Appearance"; `StartKeyframeValue` base64 blob (the data) |
| `PointComponentParam` (ca81d347-309b-44d2-acc7-1c572efb973c, v4) | Text "Position" `StartKeyframe` = `-91445760000000000,X:Y,0,0,0,0,0,0,5,4,0,0,0,0` and `CurrentValue` `X:Y`; X, Y = fraction of the frame (0..1); Alpha: 0.5:0.5273 |
| `VideoComponentParam` scalar params (fe47129e..., cc12343e..., a4ff2d6e...) | Scale 200 default, Horizontal Scale, Rotation, Opacity 100, start 1, end 1, Parent Width/Height/Rotation (defaults copied from the donor; Scale/Opacity edits not exercised) |
| `SubClip` -> per-use `VideoClip` (9308dbef-..., v11) | `InPoint`/`OutPoint` ticks (the tool sets Out = In + duration); `ClipID` new GUID |
| `MasterClip` "Graphic" (fb11c33a-..., v12) | not listed in the bin: no ClipProjectItem. `LoggingInfo`, `Clips` -> VideoClip -> `VideoMediaSource` (OriginalDuration 10973491200000000, i.e. infinite) -> `Media` |
| `Media` (7a5c103e-..., v30) | synthetic: `FilePath` and `ActualMediaFilePath` = 1196574294 (ASCII "GRFV"), `Infinite` true, Title "Graphic"; `VideoStream` CodecType 1431194446 ("UNKN"), IsStill, AlphaType 1 |
| `VideoClipTrack` | the item is added as `<TrackItem Index="n" ObjectRef=...>` under `ClipItems/TrackItems` (element absent on an empty track) |

A whole graphic is 34 objects (text, 22 params). Cloning = copy the closure of the item, new ObjectIDs/UIDs/ClipID/BinaryHash keys,
attach to the track, bump `NextID`.

### Text blob, JSON (UTF-16LE): keys written by the tool (all others as in a stock mogrt)
`mTextParam.mAlignment` (0 left, 1 right, 2 center: AE justification; center = default, others unverified until the r1 frames),
`mLeading`, `mShadow*`, `mStyleSheet.mText` (line break = `\r`), `mFontName.mParamValues[0][1]` (PostScript name, e.g. `MyriadPro-Regular`),
`mFontSize` (points; 100 default; in a 3840x2160 sequence 150 gives ~35 % of frame height), `mFillColor` (24-bit integer 0xRRGGBB:
255 rendered blue), `mFillVisible`, `mStrokeColor`/`mStrokeVisible`/`mStrokeWidth`, `mTracking`, `mKerning`, `mFauxBold`, `mFauxItalic`, `mCapsOption`.

### Text blob, FlatBuffers (read by decoding; style slots from the table dump of t_alpha, partly interpreted)
Root table (slot 0 -> style table, two bool slots); style table has 45 slots (most absent). Seen: slot 4 = alignment (2), slot 12 = font size
float (100.0), slot 14 = float 10.0 (= mShadowOffset), a vector of runs holding [font name string, text string]. Text change is
supported (`c7_fbtext.py`); style slots of the FlatBuffer are NOT written by the tool (use the JSON format for styling, or change the
FlatBuffer by hand: unverified). `c7_fbtext.py` rebuilds Premiere's bytes exactly: Alpha -> "Hello there wide world" and the three caption
blocks, both directions (5 byte-identical rebuilds). Rule it encodes: the string is followed by a 2-aligned vtable, so the string end is
the first position >= start+4+len+1 with `% 4 == 2`; everything after shifts by the difference and every uoffset / table-vtable soffset
that crosses the string is corrected.

### Shape (`AE.ADBE Shape`, from `t_cl2.prproj`)
- Params: `Path` (ArbVideoComponentParam, binary blob), `Appearance` (JSON blob), Transform/Position/Scale/Rotation/Opacity/Anchor as for Text.
- Path blob (rectangle, read from a Premiere rectangle 724 x 200): u32 2, u32 4 (vertices), 4 vertices of 7 float32 (0.0, then three identical
  x,y pairs: tangent in, point, tangent out; corners (0,0),(w,0),(w,h),(0,h)), then one byte 1 (closed). 121 bytes. Curves/other shapes: unverified.
- Appearance JSON: `{"mStyle":{"mFillColor":int,"mFillVisible":bool,"mStrokeColor":int,"mStrokeVisible":bool,"mStrokeWidth":px,"mShadow*":...},"mVersion":1}`.
- A template graphic can carry several components (Classic Lower Third: 2 Text + 1 Shape + a `ComponentPinMap` (`ComponentPinVectorSerializer`
  with `ComponentPinSerializer` ChildPinID/ParentPinID = component ids) that parents the texts). The tool keeps only the Shape component and
  drops the pin map.

### Captions (native caption track), from `cap1.prproj` (create_caption_track on an imported .srt)
| Object | Fields |
|---|---|
| `ClipProjectItem` "caps.srt" in the root bin | `Node/ID` = NextID; points to the MasterClip |
| `MasterClip` -> `TranscriptClip` (9e0179bb...) -> `DataMediaSource` (ff36343e..., OriginalDuration = last cue end) -> `Media` (FilePath = the .srt, RelativePath `.\caps.srt`, Title, FileKey) + `DataStream` (Duration = last cue end, FrameRate 8467200000) | srt is imported as a data clip |
| `CaptionCollection` (9b9f6927...) | `CaptionMap/CaptionMapItem` Index n: `First` = cue END ticks (exact), `Second` -> `Caption`; `Metadata` JSON (mCaptionsAreaRatio 0.8, mMaxCharactersInRow 40, mMaxNumberOfRow 24, mLanguageGroup 5...); `StreamFormat` 1330660686 (subtitle) |
| `Caption` (d4ca6d5e...) | `BlockVector` -> `Block`; `TimeStart`, `TimeEnd` ticks, exact cue times |
| `Block` (d3782b80...) | `FormattedTextData` FlatBuffer blob (font LucidaConsole, text, "AnimationType" string); the caption carries the carrier, the track item's Block is an empty reference with the same `BinaryHash` |
| `CaptionDataClipTrack` (b9d20db2...) in the sequence's `DataTrackGroup` | `Tracks/Track` ObjectURef (element absent until a caption track exists), `NextTrackID` 1 -> 2; `MediaType` d8143ffe-eec4-4d2a-a909-d5f7bf094dc5; `CaptionDataTemplateStyle` FlatBuffer blob (track style) |
| `CaptionDataClipTrackItem` (541ba122...) per cue | `Start`/`End` = cue times floored to a whole sequence frame (25 fps: 0.5 -> 0.48 s, 3.2 -> 3.2 s); `SubClip` ("SyntheticCaption") -> own `MasterClip` -> `TranscriptClip` whose `InPoint`/`OutPoint` = 3600 s + exact cue start/end; `DataComponentChain`; `BlockVector` -> `Block` |
Per cue: 12 objects in the item closure + Caption + Block; fixed part about 15 objects.

### Graphics white luminance
`ProjectSettings/ColorManagementSettings` JSON key `graphicsWhiteLuminance` (nits; Premiere default 203). Premiere also drops
`"enableLogColorManagement":2` from that JSON and from `VideoTrackGroup/ColorManagementSettings` when it saves a changed value (cosmetic,
not written by the tool). `VideoTrackGroup/IsGraphicsWhiteSameAsProject` was false in both projects.

## Functions
| function | how it was captured | what it writes | tool command that reproduces it | status | proof files |
|---|---|---|---|---|---|
| add_title (text) | add_title "Alpha" / "Hello there wide world" on V2, base saved before and after | a 34-object graphic on the track (see Objects); text in the Source Text blob | `c7_graphics_captions.py title IN OUT --text T [--start S --dur D --track N --seq NAME]` | render (b3, d3: Premiere opened, rendered, re-saved; two lines with `\n`) | t_alpha.prproj, b3.prproj, d3.prproj |
| add_title: text content | same, plus JSON and FlatBuffer blob edits | `mText` (JSON) or the string (FlatBuffer) | `title --text`, `set-text IN OUT [--clip OID] --text T` | render (FlatBuffer: x5_f.png; JSON: w2_json.png; same-length: w1_bravo.png) | w1_bravo.png, w2_small.png, x5_f.png |
| add_title: font | not capturable (the MCP refuses font_family on Premiere templates) | JSON `mFontName` (PostScript name) | `title --font PSNAME` | render: ArialMT, Arial-BoldMT (sans, bold visible in b3_f1/b3_f2, d3_f2); MyriadPro-Regular default | b3.prproj, b3_f1.png, b3_f2.png, d3_f2.png |
| add_title: font size | font_size refused by the MCP | JSON `mFontSize` | `title --size S` | render: 150 (w2); 40 and 200 (d3: cap height 57 px for 40, bold 200 spans 1373 px width in a 3840 frame) | w2_small.png, d3_f1.png, d3_f2.png |
| add_title: fill colour | fill_color refused (needs an exposed MGT control) | JSON `mFillColor` 0xRRGGBB | `title --color RRGGBB` | render (w2: 255 = blue) | w2_small.png |
| add_title: stroke | n/a | JSON `mStrokeVisible`, `mStrokeColor` (0xRRGGBB, 0 = black allowed), `mStrokeWidth` | `title --stroke RRGGBB --stroke-width W` | render: black stroke width 10 on yellow size 150: 84121 black pixels around the fill (d3_f0.png); width 1 gave a thin white line (the earlier black request was written as white by a bug, fixed) | d3.prproj, d3_f0.png |
| add_title: position | position is the Text component Position param | `PointComponentParam` Position `X:Y` (0..1 of frame) | `title --x X --y Y` | render: with left alignment x 0.1 puts the text's left edge at 0.104 of the frame width; right alignment x 0.9 puts the right edge at 0.899; y 0.2 puts size 40 text centred at 0.187 of the height (b3, d3) | b3_f0.png, b3_f1.png, d3_f1.png |
| add_title: alignment | MCP refuses `align` | JSON `mAlignment` 0 left / 1 right / 2 centre | `title --align left\|center\|right` | render: left and right anchor at Position x as above; centre centred (b3) | b3.prproj, b3_f0..2.png |
| add_title: duration / start | `duration_seconds`, `start_seconds` | `TrackItem/Start`, `End`; per-use VideoClip `OutPoint` = `InPoint` + duration | `title --start S --dur D` | render (x3 frames at 1.0/2.5/4.0 s show the right captions); the MCP reports duration verified | x3_f0..2.png |
| add_text_overlay | MCP: "Unavailable: Premiere exposes no API to create caption clips from raw text" | nothing (the tool is a stub) | none | changes nothing | s_*.json |
| shapes (Essential Graphics rectangle) | cloned from a stock title that contains a Shape (Classic Lower Third Two Lines); the MCP has no shape tool | `AE.ADBE Shape` component with Path and Appearance blobs; Position = top-left corner as a fraction of the frame; size in frame px; fill, stroke colour and width | `shape IN OUT --w PX --h PX --fill RRGGBB --stroke RRGGBB --stroke-width PX --x --y [--start --dur --track]` | render: g4 and g5 opened, re-saved; rectangles 600x150 at (0.1,0.1) measured 384..983 x 216..365 px in a 3840x2160 frame; (0.6,0.1) and (0.6,0.5) at 2304 / 1080 px; fill and white stroke colours exact; sh7 blue fill + yellow stroke | g4.prproj, g4_f0..3.png, g5_f0.png, sh7_f0.png |
| add_caption_graphics (burn captions as graphics) | MCP places one graphic per caption; same objects as add_title, one per cue | N text graphics | `caption-clips IN OUT --srt F.srt [--size S --color C --track N]` | render (x3: three cues, correct text and timing) | x3.prproj, x3_f0..2.png |
| create_caption_track (native captions from .srt) | import_media of caps.srt, then create_caption_track; before/after compare | see Captions table | `caption-track IN OUT --srt F.srt [--media-path WINPATH]` | render: v7cap.prproj (3-cue .srt written onto a fresh 26.5.3 base) opened in Premiere 2026; `export_frame` of the sequence shows the caption burned in inside each cue window and nothing outside it: white caption pixels in the caption band at 0.2 s 0, 0.4 s 0, 0.6 s 768 ("HELLO ONE"), 1.0 s 768, 1.4 s 768, 1.7 s 0, 2.1 s 1256 ("SECOND CUE HERE"), 2.5 s 1256, 3.1 s 1256, 3.4 s 0 (gap), 4.2 s 516 ("THIRD"), 4.9 s 0. No caption read tool works: `read_sequence_captions` answers captionReadSupported false, trackCount 0; `get_full_sequence_info` has no caption field | v7cap.prproj, cap_f*.png, cap_g*.png, r1.jsonl, r3.jsonl (run folder c7_graphics_captions) |
| caption text / timing / style | cue text = Block FormattedTextData FlatBuffer; times = Caption TimeStart/End (exact) and track item Start/End (frame floored); style = `CaptionDataTemplateStyle` blob | | text and timing via `caption-track` (text, timing only) | render: text = the .srt cue text, as rendered; timing = frames above: cue 1 (0.5-1.5 s) on at 0.6/1.0/1.4, off at 0.4/1.7; cue 2 (2.0-3.2 s) on at 2.1/2.5/3.1, off at 3.4 (gap to the next cue at 3.6 s); cue 3 (3.6-4.8 s) on at 4.2, off at 4.9. Sub-frame edges (the floor to a 25 fps frame) not measured | v7cap.prproj, cap_g*.png |
| caption style (font, size, colour, position of native captions) | no server tool changes caption style: the 26.5.3 tool list (all tools with caption/style in name or description, read from tools.json) has only create_caption_track, add_caption_graphics, build_caption_artifact, get_caption_style_guidance (advice text), retime_caption_file; create_caption_track's own description says "Captions import with Premiere's default style; styling, per-word colour, and Upgrade Caption to Graphic stay manual" and "speaker colours cannot be applied to a native caption track" | nothing capturable | none | not possible: the server cannot change a native caption's style, so there is no before/after pair to decode and no getter (read_sequence_captions: captionReadSupported false); the style blob (`CaptionDataTemplateStyle`) stays as the donor wrote it. Tried: tool list and descriptions of every caption tool | tools.json |
| retime_caption_file | MCP tool edits a local SRT/VTT, never the project | nothing in the .prproj | `retime-srt IN.srt OUT.srt --shift SEC` (local file; to apply it to a project, re-run `caption-track` on a project without the track) | changes nothing in a project | caps_shift.srt |
| import_mogrt | import of the stock "Basic Title.mogrt" (mg2) vs add_title (t_alpha) | the same 34-object graphic plus `MogrtIdentifier` = the template capsuleID; no .mogrt path is stored; the template's JSON text blob is converted to a FlatBuffer by Premiere on import | `title` clones the same objects (text blob in JSON); an arbitrary .mogrt is NOT imported by the tool | render: stock templates beyond Basic Title: the server imported "Bold Web Caption.mogrt" (v7mgA.prproj) and "Angled Title.mogrt" (v7mgB.prproj) into fresh 26.5.3 projects; `title --donor <that project> --noedit` clones the graphic onto a fresh base, `set-text --clip 111` changes the text in the FlatBuffer (template style kept). Premiere opened both (v7mgA_u, v7mgB_u): `get_track_info` Video 2 = 1 clip "Graphic" 1.0-4.0 s; `export_frame` at 2.0 s shows "TOOL MGA" in Bebas Neue, bottom centre (A) and "TOOL mgB" in a thin serif (Lato-Thin not installed, fallback), centre (B): different looks, text as set; at 0.5 s no graphic (31886 / 33215 differing px vs 2.0 s). `get_mogrt_component` refuses both ("Premiere-authored graphic: no MOGRT parameter component"; components Opacity, Motion, Vector Motion, [Alpha Glow, Basic 3D, Mosaic (Legacy) for B], Text). Tool change: `title --noedit` keeps the donor's text blob instead of overwriting it with the generic JSON text; the tool still has no .mogrt path argument (the donor project comes from the server's import_mogrt) | v7mgA_u.prproj, v7mgB_u.prproj, mgA_f2.png, mgB_f2.png, mgA_f0.png, mgB_f0.png |
| import_mogrt: After Effects-made .mogrt | n/a | n/a | none | not done: needs an After Effects-made .mogrt (left for the user) | |
| mogrt editable parameters (After Effects templates, `clientControls`) | 16 of the 77 stock .mogrt are After Effects-made (`authorApp` aefx, `project.aegraphic`: [AE] Sports Package and [AE] Video Gaming Package). import_mogrt of Sports Lower Third Side into a fresh 26.5.3 base (m2_before), then the server's own set_effect_property on component `Graphic Parameters` (AE.ADBE Capsule): `Align Right` true and `Main Color` [1,255,0,0], save (m5) | the track item's own capsule component (copy of the master defaults) has its param objects changed: checkbox StartKeyframe false -> true, colour StartKeyframe = packed colour (the same two objects as `set-check` / `set-color` write) | `s3d_mogrt.py set-color IN OUT --clip ID --control "Main Color" --rgb FF0000` and `set-check ... --control "Align Right" --value true` on m2_before gives f2 | readback: get_mogrt_component lists the exported controls (Text, Title, Subtitle, Styling, Main/Secondary/Highlight/Title/Subtitle Color, Align Right, Align Top); on m5 (server-set, Premiere-saved) and on f2 (tool-written, opened) it returns Main Color [1,255,0,0], Align Right true, Align Top false; prproj_compare m5 vs f2: no param object differs (only save stamps and view state). Server note: a colour value with alpha 255 is stored as given (m2), use alpha 1 | m2_before.prproj, m5.prproj, f2.prproj, m5.jsonl, m4.jsonl, pr3_c/scan.py |
| create_mogrt_recipe / batch / library tools | write .mogrt files or library entries outside the project | nothing in the .prproj | none | changes nothing | |
| list_stock_titles | reads local .mogrt files | nothing | none | changes nothing | stock.json |
| set_graphics_white_luminance | get (203) then set 300, save, compare | `graphicsWhiteLuminance` in ProjectSettings ColorManagementSettings | `white-luminance IN OUT --nits N` | readback (wl450.prproj opened: `get_graphics_white_luminance` = 450) | wl300.prproj, wl450.prproj |

## Rules and traps
- Premiere does not rewrite the text format on open: a JSON blob stays JSON through open + save. A FlatBuffer blob of a different length
  needs its offsets corrected; do not patch bytes by hand (use `c7_fbtext.py`).
- CAUSE of the r1 stall (found, fixed, render-verified): `clone_graphic` replaced the key of every hash CARRIER but left the REFERENCES to it (empty `<PremiereFilterPrivateData BinaryHash="k"/>` elements of several components share ONE carrier) on the old key: dangling hash references. Premiere then hangs in `open_project` behind a blank modal window ("likely_blocked_by_dialog", 4+ minutes, `{ESC}` ends it) and the server sets HOST_RECOVERY_REQUIRED. The title donor has no shared carriers, so titles never hit it. Fix in the tool: one old-key -> new-key map for the whole copy, and `keep_components` hands a carrier whose component was dropped to the first surviving reference. Check any written file: every `BinaryHash` reference needs a carrier.
- Not the cause (tested): Arial fonts, left/right alignment, stroke, `\r` line break, positions (b3 opened and rendered), the donor's MogrtIdentifier, IntroDuration/OutroDuration, Roboto Slab text. The donor c7_t_cl2.prproj itself opens (donor_cl2).
- The stock donor template animates its shape: `<Keyframes>` on Position, Opacity (fade) and Horizontal Scale override the static StartKeyframe, so a written Position was ignored and the box slid. The tool strips every `<Keyframes>` and sets `IsTimeVarying` false on the cloned graphic. The donor has Scale 200: path px x 2 = frame px (the tool halves --w/--h).
- `HOST_RECOVERY_REQUIRED` appears after other agents' `close_project` calls; `inspect_operation_recovery {"backend":"cep"}` then
  `acknowledge_operation_recovery` with the returned revisions and `reviewed:true` clears it (done by tests/c7_graphics_captions/go2.sh).
- The MCP's `import_mogrt` rejects the .mogrt files its own add_title bakes ("Unexpected token BOM"): use the stock file under
  `C:\Program Files\Adobe\Adobe Premiere Pro 2026\Essential Graphics\`.
- Fonts: stock Premiere titles use MyriadPro-Regular (ships with Premiere) or Adobe fonts (RobotoSlab...). Do not clone a graphic whose text
  uses a font that is not installed; the tool uses MyriadPro-Regular by default.
- `export_frame` writes the whole sequence frame (3840x2160 for the UHD preset) as PNG with alpha; compare after compositing.
- Premiere changes `OriginalDuration` of the sequence's Video/AudioSequenceSource and `MasterClipChangeVersion`, and adds `ESP.*`
  properties on the audio item, when it adds a graphic. The tool does not write these; Premiere accepted the file without them.

## Not done
- Shape text-free graphic only: the shape component sits in a graphic that keeps the Classic Lower Third identity (MogrtIdentifier rewritten to the plain title identifier by the tool; Premiere accepted it). Corner radius, other shapes: not done.
- Style of FlatBuffer text blobs (size, colour, font) by field: only text is writable in that format; the JSON format covers styling.
- Caption styling (`CaptionDataTemplateStyle`), per-caption position, caption formats other than subtitle (608/708/teletext/EBU), a second
  caption track, caption `Metadata` language.
- Reading a caption track back: no MCP tool can (`read_sequence_captions`: captionReadSupported false). Proof is by exported frames (captions render burned in on `export_frame`).
- After Effects-authored .mogrt (exposed controls): captured with the stock Sports/Gaming .mogrt (row `mogrt editable parameters`); Premiere-authored stock mogrt: same objects as `title`.
- Shapes other than rectangles (ellipse, polygon, bezier tangents), gradient or multiple fills.
- Graphic keyframes (animated text/position), Essential Graphics layers with several text runs of different styles.
- Fallback if text could not be written (not needed here): render the graphic elsewhere with alpha (tests/media/overlay_alpha_360.png) and place it as a clip.
