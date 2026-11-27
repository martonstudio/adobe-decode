# c8_markers_metadata: markers, colour labels, metadata

Premiere 26.5.3 (Windows). Captured with `ppro_mcp.py` (before/after saves, `prproj_compare.py --ignore-view`). Tool: `tools/c8_markers_metadata.py`. Fixtures and logs: `tests/c8_markers_metadata/` (M0 = Premiere-made base: project with clipA, clipB, sequence "SeqM" holding clipA; M1..M3, T1, T2, L0, L1 = Premiere-made captures; F*, U*, G1 = written by file; R_* = Premiere's re-save of a file written by file).

## Blocking assumption: CONFIRMED (readback)
A sequence marker written by file opens in Premiere and reads back through `list_markers`, with no other index to update:
- F1 = M0 (sequence has NO `MarkerOwner`) + new `Markers` object + new `Marker` object + `MarkerOwner` on the sequence. `list_markers` returned the marker (name, comment, colour 3, 1 s, type Comment).
- `MasterClipChangeVersion` of the sequence's MasterClip was left unchanged (13) in F1. Premiere accepted it. Premiere raises it itself on its own adds (13 -> 25 for one marker, -> 83 for eight); it is not needed for the file to open or read back.
- Premiere re-saved F1/F2/F3/U1/U2 (R_*.prproj): the Marker and Markers objects come back byte-identical (only ObjectID renumbering, MasterClipChangeVersion and view state differ).

## Objects and fields

### Markers (ClassID `bee50706-b524-416c-9f03-b596ce5f6866`, Version 4)
One per marker owner. Children in order: optional `<Markers Version="1">` list, `<ByGUID>byGUID</ByGUID>`, `<LastMetadataState>`, `<LastContentState>`.
- List entry: `<Marker Version="1" Index="n"><First>marker GUID</First><Second ObjectRef="Marker id"/></Marker>`. Index counts from 0. Premiere writes the entries sorted by GUID string (observed on 4, 8 and 12 markers); tool does the same. No list element at all when the owner has no marker (Premiere's empty clip Markers objects look like that; tested U2: list removed after deleting the last marker, opens, 0 markers).
- `LastMetadataState` all-zero GUID in every Premiere file seen; `LastContentState` is a GUID on source-clip owners (e.g. `84df6aca-...-e34e00000024`) and all-zero on a sequence's new Markers. Not changed when a marker is added (compare M0 -> T2); file-written markers with the owner's value untouched read back.
- Owners:
  - Sequence: `<MarkerOwner Version="1"><Markers ObjectRef="N"/></MarkerOwner>` directly after the sequence's `<Node>` and before `<PersistentGroupContainer>`. The element is absent until the first marker. The tool creates it.
  - Project item (source clip): the `MarkerOwner/Markers` ref of the MasterClip's VideoClip (and of its AudioClip/s: they share the same Markers object). Premiere creates these (empty) on import. The per-use VideoClip/AudioClip of every timeline clip of that source holds the SAME Markers ref, so source-clip markers appear on all its timeline instances.
  - Timeline clip own markers: not captured (see Not done).

### Marker (ClassID `a45508e0-3ff7-4d04-90a7-2e0dfff4c910`, Version 3)
Single child `<DVAMarker>` whose text is JSON (quotes unescaped in XML text, `& < >` escaped), keys in alphabetical order, no whitespace:
`{"DVAMarker":{"mComment":s,"mCuePointList":[{"mKey":"keywordExtDVAv1_<random GUID>","mValue":"{\"color\":N}"}],"mDuration":{"ticks":n},"mMarkerID":guid,"mName":s,"mStartTime":{"ticks":n},"mType":s}}`
| field | meaning / units / allowed |
|---|---|
| mMarkerID | GUID, equals `<First>` in the Markers list |
| mName, mComment | strings; empty string allowed (`mComment` is present even when empty: unverified for empty, Premiere always wrote it); non-ASCII and `& < > "` read back (F2) |
| mStartTime.ticks | integer ticks (254016000000 per second), from the start of the sequence, or from the source's start for a clip marker. Premiere snaps to the frame: 25 fps frame = 10160640000 ticks. By file any integer worked in the fixtures written (frame-snapped) - unsnapped times unverified |
| mDuration.ticks | absent on a point marker. Present = range marker, length in ticks. A duration 0 is never written |
| mType | `Comment`, `Chapter`, `Segmentation`, `WebLink` (readback of all four). `FlashCuePoint`: the server cannot create it, written by file it reads back (row below) |
| mCuePointList[0].mValue | `{"color":N}`, N = packed 32 bit, alpha ff, byte order A B G R. Key `keywordExtDVAv1_<GUID>`, GUID random per marker (no meaning found) |
Colour index -> N (index as in the MCP `color` / `color_index`; readback of all 8 through `list_markers` color):
| idx | name | N | hex |
|---|---|---|---|
| 0 | Green | 4281828977 | ff378671 |
| 1 | Red | 4281740498 | ff362cd2 |
| 2 | Purple | 4289825711 | ffb18baf |
| 3 | Orange | 4280578025 | ff246fe9 |
| 4 | Yellow | 4281049552 | ff2ba1d0 |
| 5 | White | 4294967295 | ffffffff |
| 6 | Blue | 4294741314 | fffc8d42 |
| 7 | Cyan | 4292277273 | ffd6f419 |
Arbitrary N (not one of the 8): `--argb` writes it; Premiere's marker read returns colour index -1 for it (tried 4 values, c8_markers_metadata/w8_argb2.prproj). Types carry no extra fields: a WebLink has no URL/target field in what the MCP can write (Premiere's UI has them: not captured).

### Colour label (project item and its clips)
- `ClipProjectItem/ProjectItem/Node/Properties/Column.PropertyText.Label` = `BE.Prefs.LabelColors.<i>`, i = 0..15 (set_color_label index).
- Same string in `asl.clip.label.name` of every VideoClip/AudioClip of the item's MasterClip (`Clip/Node/Properties`).
- `asl.clip.label.color` is a cached RGB integer (observed: label 1 = 6769408, 3 = 8851829, 5 = 19005). Premiere's own `set_color_label` does NOT change it (L0 -> L1: 16 items relabelled, only the two name fields changed). Table of the 16 numbers: not obtained.
- Defaults: a video file imports with label 1, a still image with 3, a sequence with 5 (Premiere preferences, unverified as a rule).
- Index names (from the MCP description, not seen in the file): 0 Violet, 1 Iris, 2 Caribbean, 3 Lavender, 4 Cerulean, 5 Forest, 6 Rose, 7 Mango, 8 Purple, 9 Blue, 10 Teal, 11 Magenta, 12 Tan, 13 Green, 14 Brown, 15 Yellow.

## Functions
CLI: `python3 tools/c8_markers_metadata.py <op> IN OUT ...` (see its header). Status words as in the brief.
| function | captured | writes | tool command | status | proof |
|---|---|---|---|---|---|
| add sequence marker | add_marker, save before/after (M0 -> M1) | Markers object + Marker object + MarkerOwner on a sequence that had none | `add-marker IN OUT --seq SeqM --time 1 --name N --comment C --color 3 --fps 25` | readback (list_markers) | F1, R_F1 |
| add several sequence markers, 8 colours, 4 types, unicode and `& < > "` text, range markers | add_marker x8 (M3), add_marker_to_project_item x4 (T1) | as above, one Marker per marker, list sorted by GUID | `add-marker` repeated (`--color 0..7`, `--type`, `--duration`) | readback: names, comments, colour index, type, start, end all as written | F2 (tests/.../build_f.py), s7.log |
| marker colour index -> number | M3 | `{"color":N}` table above | `--color`, `--argb N` | readback: 8 palette indexes read back as written. Non-palette N (4294901760, 4278255360, 4278190335, 4286595104) opened and read back through list_markers and get_full_sequence_info as color/colorIndex -1 (not snapped to a palette entry, not reset to another colour; name, time, type unchanged); control marker --color 3 in the same file read 3. Whether Premiere keeps N internally cannot be read (no getter returns N) | F2, c8_markers_metadata/w8_argb2.prproj, rd2.jsonl |
| marker type Comment/Chapter/Segmentation/WebLink | T1 | mType | `--type` | readback incl. get_sequence_markers_by_type Chapter=1, WebLink=1 | F2 |
| marker type FlashCuePoint | the server cannot create it: add_marker_to_project_item `type` enum is Comment, Chapter, Segmentation, WebLink; add_marker has no type | Marker with mType FlashCuePoint, same DVAMarker as the other types | `add-marker IN OUT --seq SEQ --type FlashCuePoint ...` (added to TYPES) | readback: p2c8_fcp.prproj (fresh 26.5.3 base, marker written by file) opened; list_markers returns name flash, type FlashCuePoint, 1 s; get_sequence_markers_by_type FlashCuePoint count 1 | p2c5_base.prproj, p2c8_fcp.prproj |
| update sequence marker (name, comment, colour, type, time, duration, remove duration) | by file only; Premiere's update_marker not captured | rewrites the DVAMarker text of the existing Marker object | `update-marker IN OUT --guid G [--name --comment --color --type --time --duration --fps]` | readback (name, colour 7, Chapter, start 4.52, end 6.52) | U1, R_U1 |
| delete sequence marker | by file only | removes Marker object and list entry; empty owner keeps no list element | `delete-marker IN OUT --guid G` | readback (U1 11 left; U2 0 left, opens) | U1, U2 |
| project item (source clip) marker | add_marker_to_project_item on clipA (M0 -> T2) | list inserted into the existing Markers object of the MasterClip's clip; Marker object added; MasterClipChangeVersion raised by Premiere | `add-marker IN OUT --item clipA_720p25_5s.mp4 ...` | readback (get_clip_markers: name, comment, start, end, colourIndex 2) | F3, R_F3 |
| marker on a timeline clip | add_marker with the REAL node id (from get_clip_at_position; k2) | none: the server answers "Timeline clips have no marker collection on this Premiere host; clip markers belong to the source project item and appear on every use of that media"; in the file the per-use clip shares the source's Markers object | use `add-marker --item NAME` (project item markers appear on every use) | settled: there is no separate timeline-clip marker store; a marker on a timeline clip IS a source-item marker (readback of the latter: F3). The refused call returned outcome unknown and set HOST_RECOVERY_REQUIRED | k2.log, F3 |
| colour label, project item | set_color_label x16 on 16 imported stills (L0 -> L1) | Column.PropertyText.Label on ClipProjectItem + asl.clip.label.name on its clips | `color-label IN OUT --item NAME --index 0..15` | readback: G1 (clipB index 9 by file) -> get_color_label 9; clipA 1 and SeqM 5 unchanged | L0, L1, G1, s13.log |
| colour label, timeline clip | `select_clips_by_color` (reads the label of timeline clips) on LB1 / LB2 (written by file), node ids from get_selected_clips | a timeline clip takes its label from the SOURCE project item (`Column.PropertyText.Label` / the item's clips). The per-use clip's own `asl.clip.label.name` is ignored | `color-label IN OUT --item NAME --index I` (changes every timeline use); `clip-label` writes the per-use copy only (no effect on Premiere) | readback: LB2 (clipA item label 9): select_clips_by_color 9 selects both clipA clips, 1 selects none; LB1 (per-use name 9, item still 1): 9 selects none, 1 selects both. get_color_label/set_color_label with a timeline node id: Item not found | LB1, LB2, k3.log, k4.log |
| metadata: Log Note (set_metadata, packet project, field `Column.Intrinsic.LogNote`) | M0 -> set_metadata -> save (MD0 -> MD1) | `<LogNote>text</LogNote>` in the `ClipLoggingInfo` of the item's MasterClip, right after `<ClipName>` (order: ClipName, LogNote, TimecodeFormat, MediaInPoint...); MasterClipChangeVersion +1 | `log-note IN OUT --item NAME --text T` | readback: `get_metadata` on MD1 (Premiere-written) and on LN1 (written by file, same bytes as MD1 for this element) both return `Column.Intrinsic.LogNote = lognote text` | MD0, MD1, LN1 |
| metadata: Scene, Shot, Comment, Description (set_metadata `Column.Intrinsic.Scene` ...) | the server answered "Premiere did not return the requested field value after the write" (Scene alone, and Scene after LogNote), outcome unknown, which sets HOST_RECOVERY_REQUIRED for everyone | unknown | none | not possible through the MCP (the write is refused or unreadable; do not retry, each try locks the host) | m1.log, m3.log |
| metadata: XMP packet (set_metadata packet xmp, set_xmp_metadata) | run on a COPY of the media (p2c8_tone.wav, copy of tone440_mono_10s.wav) so no shared media is touched: get_xmp_metadata, set_xmp_metadata (dc:description), get_xmp_metadata, save; before/after compare p2c8_before -> p2c8_x0 | nothing in the .prproj: only MasterClipChangeVersion 3 -> 4 and the build stamp differ (52 objects both, no XMP text in the file); the XMP is written into the media file (the copy now holds dc:description "pr2 xmp test") | none | changes nothing: the project file holds no XMP; the server's set_xmp_metadata reported verified, get_xmp_metadata returned dc:description[1] = pr2 xmp test | p2c8_before.prproj, p2c8_x0.prproj, p2c8_tone.wav, m8b.jsonl |
| metadata: project metadata schema (add_custom_metadata_field) | add_custom_metadata_field (pr2Field, label PR2 Field, String) on a copy of a fresh base, get_project_panel_metadata, save; before/after p2c8_sch_before -> p2c8_s1 | nothing: the field name is not in the saved file; the only differences are build stamp, last-known-good path, open-sequence list, a list-view state, MasterClipChangeVersion 4 -> 5, Media RelativePath/CCFileModTime (save noise); the server answers committed with no readback ("Premiere does not expose a schema-field enumeration readback") | none | changes nothing: the custom field does not reach the .prproj | p2c8_sch_before.prproj, p2c8_s1.prproj, m8c.jsonl |
| metadata: project panel metadata (set_project_panel_metadata) | pr2_c1b: get_project_panel_metadata (about 400 metadata_path entries); set with the identical XML; set with one metadata_path added (namespace http://example.com/pr2/, pr2Panel); set with the last entry removed; get after each; save; compare | identical XML: accepted. Add one path: refused. Remove one path: refused. Both with "Premiere did not return the requested Project panel metadata XML after the write. The update is not reported as successful; inspect get_project_panel_metadata before retrying."; a get afterwards and a save show no pr2Panel and the saved file differs from the before-file only by save noise (m8_before2 -> m8_s4: build stamp, last-known-good path, a list-view state, MasterClipChangeVersion) | none: nothing changes, so nothing to write | not possible: Premiere's Project panel metadata setter only accepts the XML it already holds (add and remove each refused, state unchanged; three attempts, add twice and remove once). The column and schema entries that do appear in a saved file come from add_custom_metadata_field (row above) and are global to the Premiere session: a project saved later holds 460 Column objects (was 58) and the pr2Field schema although this run never set it | m2.jsonl, m4.jsonl, m5.jsonl, m7.jsonl, m8_before2.prproj, m8_s4.prproj |

## Rules and traps
- A server-side lock `HOST_RECOVERY_REQUIRED` (also set by `set_metadata` of Scene/Shot/Comment and by `add_marker` with a timeline node id, even with a valid id) stops every write call of every agent after ANY call whose outcome is unknown (for example `add_marker` with a node_id that does not exist: "Clip not found" + receipt outcome `unknown`). It is shared by all agents. Do not send such calls. Waiting works: other agents clear it. Never replay a call that failed that way.
- `save_project_as` refuses an existing output name: use a new name each run (no overwrite).
- Times given to Premiere are snapped to the sequence frame (add_marker 1.5 s duration at 25 fps came back 1.52 s end; the marker start 3.5 came back 3.52). Marker times by file: use `--fps` to snap like Premiere.
- The Markers list is rebuilt by sorted GUID; an empty marker set has no list element.

## Not done
- Metadata: only Log Note is captured and writable. Other project-panel fields (Scene, Shot, Comment, Description) cannot be captured: set_metadata refuses them with an unknown outcome and locks the host. Their ClipLoggingInfo element names are unknown (only ClipName, LogNote, CaptureMode, TimecodeFormat, MediaInPoint/OutPoint, MediaFrameRate seen in about 1150 clips of other projects). Custom field schema (`Project.Metadata.Schema`) and XMP: not captured.
- Colour label by file: `color-label` written (G1) and diffs the same as Premiere's own change (only the two name fields), and readback matched. Readback done (s13: index 9). The 16 `asl.clip.label.color` numbers are unknown; Premiere's own set leaves them stale, so the tool does too.
- Timeline clip markers and labels: settled, see the function table (they are the source item's).
- Marker type FlashCuePoint, WebLink URL/frame target, arbitrary colour numbers, unsnapped times: not tested.
- Premiere's own update_marker / delete_marker not captured (update and delete are proven by readback of file edits only).
