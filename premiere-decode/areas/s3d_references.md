# s3d: three parked items that needed a hand-made reference (Premiere 26.5.3, Windows, 27 Nov 2026)

Method: server tool list (451 tools, `tests/s3d/tools.json`) searched by script for names and descriptions first; experiments only where a tool exists.

## Objects and fields: After Effects-authored .mogrt (item 3)
Source file: `C:\Program Files\Adobe\Adobe Premiere Pro 2026\Essential Graphics\[AE] Sports Package\Sports Lower Third Side.mogrt` (13 AE templates ship in `[AE] Sports Package` and `[AE] Video Gaming Package`; `list_stock_titles` marks them `kind: after_effects`, the other 60 `kind: premiere`). Copied to `C:\adobe_decode\s3d\sports_lt.mogrt`. `import_mogrt` accepts it (placement verified, track 1, 0-3 s).
Written by the import (diff `m_before` -> `m_after`, `prproj_compare --ignore-view`): bin `Motion Graphics Template Media` (BinProjectItem) holding a ClipProjectItem/MasterClip "Sports Lower Third Side"; one VideoClipTrackItem on the track; two VideoComponentChains.
- Component `VideoFilterComponent`, `<MatchName>AE.ADBE Capsule</MatchName>`, `<VideoFilterType>2</VideoFilterType>`, DisplayName "Graphic Parameters", Intrinsic true. The master clip's copy carries `<PremiereFilterPrivateData Encoding="base64" BinaryHash=...>` = UTF-16LE JSON `{"capsuleparams":{"capParams":[...]}}` (5576 bytes): one entry per control with `capPropType` (0 text, 2 checkbox, 3 colour, 4 group/heading), `capPropUIName`, `capPropDefault`. The track item's copy holds the same hash as an empty reference (same carrier/reference rule as OpaqueData).
- One Param object per control, `ParameterID` = index in capParams. Text controls (Title, Subtitle) are `ArbVideoComponentParam` ClassID 313e54d4-6903-49ad-b0bf-8262cdd10f4e, `ParameterControlType` 23, value in `<StartKeyframeValue Encoding="base64" BinaryHash=...>` = UTF-16LE JSON `{"capPropFontEdit":..,"fontEditValue":["BebasNeue-Regular"],"fontSizeEditValue":[57],"fontTextRunLength":[11],"textEditValue":"Sports Team",...}`. Heading rows (Text, Styling, unnamed) are empty Arb params.
- Colours (Main, Secondary, Highlight, Title, Subtitle Color) are `VideoComponentParam` ClassID 0fde4e9f..., `<StartKeyframe>-91445760000000000,V,0,0,0,0,0,0`. V = 64-bit integer, four uint16 A,R,G,B, each 8.8 fixed point of the 0-255 value: 0x0100 F5AA F5AA F5AA = [1,245.66,..] (Main, default 0.9634 x 255); 0x0100FF00FF00FF00 = white; 0x0100000000000000 = black (derived from five stock values and the MCP readback [1,245,245,245]; not written back by file).
- Checkboxes (Align Right, Align Top) are `VideoComponentParam` ClassID cc12343e..., `<StartKeyframe>-91445760000000000,false,0,...`.
- The .mogrt path is not stored (only `BE.RushInspectorPanel.MogrtIdentifier` on the item, as for Premiere-authored ones).
- Text change (`m_after` -> `m_text`, import with `text_values {"Title":"Zebra Club","Subtitle":"second line"}`): the track item's Title/Subtitle params get their OWN carrier with a new hash (`5373ae8d-...-aaae000002b2`, tail 0x2b2 = 690 = 678 + 12, same length+12 rule as audio blobs) whose JSON has the new `textEditValue`; the master clip keeps the default. `fontTextRunLength` stays [11] after a 10-character text (Premiere does not update it; unverified whether that matters).

## Functions
| function | how captured | what it writes | tool command | status | proof |
|---|---|---|---|---|---|
| Multicam source sequence, angle switch (C4) | searched all 451 tool names/descriptions for multicam, merge, sync, angle, nest | nothing capturable: no tool creates a multicam source. `plan_multicam_angle_switches` only plans cuts for stacked ordinary tracks; `get_item_info` only reports the type | none | not possible (no server tool; `execute_extendscript` is off) | tests/s3d/tools.json |
| Enhance Speech component by server (item 2) | `list_available_audio_effects` (no Enhance Speech / Essential Sound entry; only "Vocal Enhancer"); `apply_audio_effect` with "Enhance Speech", "7f446972", "Essential Sound" on a valid audio clip | "Premiere added no component ... nothing was changed", componentCount 2 -> 2 each time | none: es_template.prproj not made | not possible | tests/s3d/aeffects.json, e2c.jsonl |
| import AE-authored .mogrt | `import_mogrt` with the Sports Lower Third Side file | see objects above | none by file (not built) | readback of the import (get_mogrt_component lists 12 controls) | m_before.prproj, m_after.prproj |
| change a .mogrt text parameter | `import_mogrt text_values` | per-item carrier with new text, see above | none | readback (textVerification verified, get_mogrt_component Title "Zebra Club") | m_text.prproj |
| change a .mogrt colour or checkbox | `set_effect_property` (effect_name "Sports Lower Third Side") refused (nothing applied); `get_effect_properties` / `list_clip_effects` do not list the "Graphic Parameters" component (standard DOM components only) | nothing | none | not possible with a server tool | m_after2.prproj (no change) |

## Rules and traps
- `import_mogrt` text_values is the only server write for a .mogrt parameter. `get_mogrt_component` reads all controls (text, colour as [A,R,G,B] 0-255, checkbox).
- After `open_project`, the active sequence can be another agent's: call `set_active_sequence` with the sequence id and check the name. Node ids stay the same across reopen of the same file only while the sequence is the same one (000f4245 read "Sports Lower Third Side" in one run and "Graphic" in another after a reopen with a different active sequence).
- One `HOST_RECOVERY_REQUIRED` was met twice (start of the job, and before the Enhance Speech run); waiting 3 minutes cleared it both times.

## Not done
- Multicam (C4): needs a Premiere-made multicam source, which only the UI can make here. Constraint: do not guess the multicam ClassIDs.
- Enhance Speech template `tests/s3d/es_template.prproj`: not made; `fxcodec.py enhance --template` still needs the (not included) templates/es_template.prproj.
- No `tools/s3d_*.py` by-file op for .mogrt import; `tools/s3d_mogrt_dump.py` (read-only dump of Capsule components) exists. A by-file text change would be: clone the Title/Subtitle carrier with new text, new hash (front random, tail = bytes + 12) on the track item's param only. Unverified.
