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
(filled in below)

## Rules and traps
- A server-side lock `HOST_RECOVERY_REQUIRED` stops every write call of every agent after ANY call whose outcome is unknown (for example `add_marker` with a node_id that does not exist: "Clip not found" + receipt outcome `unknown`). It is shared by all agents. Do not send such calls. Waiting works: other agents clear it. Never replay a call that failed that way.
- `save_project_as` refuses an existing output name: use a new name each run (no overwrite).
- Times given to Premiere are snapped to the sequence frame (add_marker 1.5 s duration at 25 fps came back 1.52 s end; the marker start 3.5 came back 3.52). Marker times by file: use `--fps` to snap like Premiere.
- The Markers list is rebuilt by sorted GUID; an empty marker set has no list element.

## Not done
(filled in below)
