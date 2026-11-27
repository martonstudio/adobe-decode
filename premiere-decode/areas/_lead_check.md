## Check of the tools together (27 November 2026, Premiere 26.5.3)

Seven of the eight area tools were run one after another on ONE Premiere-made project (two clips on V1/A1 of a UHD sequence), and the result was opened in Premiere once. Every change read back, and the picture change was measured in an export:

| step | command | what Premiere reported |
|---|---|---|
| bin | `c1_ingest.py mkbin IN OUT --name LEAD_BIN` | project item `LEAD_BIN`, type bin |
| sequence marker | `c8_markers_metadata.py add-marker IN OUT --name LEAD --comment check --color 1 --time 2 --seq SEQ1` | marker LEAD at 2 s, colour 1, comment "check", type Comment |
| video track | `c2a_sequences_tracks.py add-track IN OUT --kind video --name LEADV --seq SEQ1` | fourth video track named LEADV |
| split | `c2b_cut_editing.py split IN OUT --clip ID --at 10` | the 6-16 s clip is two clips, 6-10 s and 10-16 s, on video and on audio |
| Motion | `c9_video_effects.py motion IN OUT --clip ID --scale 50 --position 0.75,0.5 --seed <project with an edited Motion>` | Position [0.75, 0.5], Scale 50; in the export the 1280x720 clip covers x 2560-3199, y 900-1259 of the 3840x2160 frame, which is exactly 50 percent centred at 0.75 of the width |
| audio effect | `c5_audio.py add-fx IN OUT --clip ID --fx peq --template tests/c5_audio/templates/fx_templates.prproj --units --set 'EQ Band 3 Gain=-12'` | Parametric Equalizer on the clip, EQ Band 3 Gain 0.375 (the normalised form of -12 dB) |
| white luminance | `c7_graphics_captions.py white-luminance IN OUT --nits 450` | graphicsWhiteLuminance 450 |
| export | `c6_export.py render 'C:\...\X.prproj' NAME.mp4 h264 --local DIR` | H.264 3840x2160, 25 fps, 16.00 s with AAC audio |

The file opened with no "damaged project" refusal. Its 271 objects have no duplicate id and no reference without a target, apart from one entry in the Project's column list that Premiere's own files have too.

Found while doing it:
- `c9_video_effects.py motion` on a clip whose Motion was never touched needs a seed in which Motion was edited once; the tool defaults to `seeds/c9_motion_seed.prproj` (the big effects seed does not serve for this).
- `c1_ingest.py mkbin` after `c2a add-track` or `c5 add-fx`: works. Those tools end the file with `</PremiereData>` on the last object's line and `append_obj` now starts a new line; Premiere opened both cases and listed the bin.
- `c6_export.py render` takes a bare file name for the output; a full local path is refused by Premiere before anything is exported.
- Reads through the server answer for whichever sequence is active in Premiere. With several projects open, call `set_active_sequence` first or the answer is about another project.

## Premiere 2027 (27.0.0x88, Windows)
Base: a project made in 2027 by the server (`create_project`, import clipA, clipB, tone1k, `create_sequence_from_clips` S27), so its header reads 27.0.0 and 2027 shows no conversion dialog. Each tool below wrote one file from that base on the Mac; each file was opened in 2027 by the server and its value read back with the server tool named in the row.

| tool call | 2027 result |
|---|---|
| `c1_ingest.py mkbin --name LEAD_BIN` | opens; 5 items (the bin is the fifth) |
| `c8_markers_metadata.py add-marker --seq S27 --time 2` | marker LEAD, Comment, at 2 s, comment "check" (`get_sequence_markers_by_type`) |
| `c9_video_effects.py motion --scale 50 --position 0.75,0.5` | Position [0.75, 0.5], Scale 50 (`get_effect_properties`) |
| `c5_audio.py add-fx --fx peq --set 'EQ Band 3 Gain=-12'` | Parametric Equalizer on the clip, EQ Band 3 Gain 0.375 (the normalised -12 dB) |
| `c9_video_effects.py add-effect --fx 'Gaussian Blur'` | chain Opacity, Motion, Gaussian Blur (`list_clip_effects`) |
| `c9_video_effects.py transition --fx 'Cross Dissolve'` | one transition on V1, 4.52-5.52 s across the cut at 5 s (`get_track_info`) |
| `c9_video_effects.py reverse` | reversed true, speed 1 (`get_clip_speed`) |
| `c7_graphics_captions.py white-luminance --nits 450` | opens; no server tool reads white luminance, so the value is checked in the file only |

Rule: test a newer Premiere with files that version made. Files from an older version open only behind a conversion dialog, which blocks the server.
