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
| mType | `Comment`, `Chapter`, `Segmentation`, `WebLink` (readback of all four). `FlashCuePoint` exists as a filter in `get_sequence_markers_by_type` but `add_marker_to_project_item` cannot create it: unverified |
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
Arbitrary N (not one of the 8) was not tried: `--argb` writes it, unverified. Types carry no extra fields: a WebLink has no URL/target field in what the MCP can write (Premiere's UI has them: not captured).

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
| marker colour index -> number | M3 | `{"color":N}` table above | `--color`, `--argb N` | readback for the 8 indexes; arbitrary N unverified | F2 |
| marker type Comment/Chapter/Segmentation/WebLink | T1 | mType | `--type` | readback incl. get_sequence_markers_by_type Chapter=1, WebLink=1 | F2 |
| marker type FlashCuePoint | not creatable via the MCP | - | - | not captured | - |
| update sequence marker (name, comment, colour, type, time, duration, remove duration) | by file only; Premiere's update_marker not captured | rewrites the DVAMarker text of the existing Marker object | `update-marker IN OUT --guid G [--name --comment --color --type --time --duration --fps]` | readback (name, colour 7, Chapter, start 4.52, end 6.52) | U1, R_U1 |
| delete sequence marker | by file only | removes Marker object and list entry; empty owner keeps no list element | `delete-marker IN OUT --guid G` | readback (U1 11 left; U2 0 left, opens) | U1, U2 |
| project item (source clip) marker | add_marker_to_project_item on clipA (M0 -> T2) | list inserted into the existing Markers object of the MasterClip's clip; Marker object added; MasterClipChangeVersion raised by Premiere | `add-marker IN OUT --item clipA_720p25_5s.mp4 ...` | readback (get_clip_markers: name, comment, start, end, colourIndex 2) | F3, R_F3 |
| marker on a timeline clip | add_marker with node_id needs a valid node id; a wrong id leaves the host in recovery state, so not repeated | in the file a timeline clip's per-use clip shares the source's Markers object (shown by the objects), so no separate store seen | none | not captured | - |
| colour label, project item | set_color_label x16 on 16 imported stills (L0 -> L1) | Column.PropertyText.Label on ClipProjectItem + asl.clip.label.name on its clips | `color-label IN OUT --item NAME --index 0..15` | readback: G1 (clipB index 9 by file) -> get_color_label 9; clipA 1 and SeqM 5 unchanged | L0, L1, G1, s13.log |
| colour label, timeline clip | get_color_label/set_color_label with the timeline clip node id: "Item not found" | probably asl.clip.label.* on the per-use clip: unverified | none | not possible through the MCP | s10.log |
| metadata: set_metadata project packet (LogNote), XMP packet, project panel columns, custom fields | set_metadata LogNote returned `verified` (field readback) in a run whose save failed on a name clash, so no before/after file was kept; the other fields and add_custom_metadata_field were blocked by the recovery lock | field names `Column.Intrinsic.LogNote` etc.; storage place in the file (probably ClipLoggingInfo of the MasterClip, which holds ClipName/in/out/frame rate in M0) not seen | none | not captured. XMP packet writes INTO the media file: deliberately not run | - |

## Rules and traps
- A server-side lock `HOST_RECOVERY_REQUIRED` stops every write call of every agent after ANY call whose outcome is unknown (for example `add_marker` with a node_id that does not exist: "Clip not found" + receipt outcome `unknown`). It is shared by all agents. Do not send such calls. Waiting works: other agents clear it. Never replay a call that failed that way.
- `save_project_as` refuses an existing output name: use a new name each run (no overwrite).
- Times given to Premiere are snapped to the sequence frame (add_marker 1.5 s duration at 25 fps came back 1.52 s end; the marker start 3.5 came back 3.52). Marker times by file: use `--fps` to snap like Premiere.
- The Markers list is rebuilt by sorted GUID; an empty marker set has no list element.

## Not done
- Metadata (set_metadata fields, custom field schema, project panel columns): the capture run (tests/.../s9b.json) was blocked by the shared HOST_RECOVERY_REQUIRED lock; storage place unknown. Step file is ready.
- Colour label by file: `color-label` written (G1) and diffs the same as Premiere's own change (only the two name fields), and readback matched. Readback done (s13: index 9). The 16 `asl.clip.label.color` numbers are unknown; Premiere's own set leaves them stale, so the tool does too.
- Timeline clip markers and labels: the MCP cannot address a timeline clip for these (labels: "Item not found"; add_marker node_id on a wrong id sets the lock). Where Premiere stores a timeline-clip-only marker is unknown.
- Marker type FlashCuePoint, WebLink URL/frame target, arbitrary colour numbers, unsnapped times: not tested.
- Premiere's own update_marker / delete_marker not captured (update and delete are proven by readback of file edits only).
