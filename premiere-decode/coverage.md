# Premiere Pro functions: what can be done by editing the .prproj

Built by `tools/build_docs.py` from the area files; do not edit by hand.
Premiere Pro 26.5.3, Windows 10, 26 and 27 November 2026. The function list is the write tools of premiere-pro-mcp 1.31.0 (`areas/_checklist.json`), used here only to make Premiere do each thing once so the saved file could be compared.

Status words, as each area used them:
- render: a file written by the tool was exported by Premiere or Media Encoder and the picture or sound was measured.
- readback: Premiere opened a file written by the tool and reported the value.
- unverified: written by the tool, or matched object by object against Premiere's own file, but not opened in Premiere.
- not possible: no way was found; the row says why.
- changes nothing: the function does not change the project file.
- not done: not reached.

## Rows per status

| area | render | readback | unverified | not possible | changes nothing | not done | other |
|---|---|---|---|---|---|---|---|
| Project panel: import, bins, interpretation, proxies | 0 | 11 | 6 | 1 | 1 | 4 | 1 |
| Sequences and tracks | 0 | 13 | 3 | 5 | 0 | 1 | 8 |
| Cut editing: clips on the timeline | 6 | 4 | 5 | 2 | 0 | 0 | 2 |
| Video effects, keyframes, transitions | 4 | 0 | 10 | 2 | 1 | 2 | 2 |
| Audio: effects from a template, transitions, mute, ducking | 1 | 1 | 5 | 1 | 1 | 3 | 3 |
| Graphics, titles, captions | 9 | 1 | 4 | 1 | 4 | 0 | 1 |
| Markers, colour labels, metadata | 0 | 8 | 3 | 1 | 0 | 3 | 0 |
| Export, presets, Media Encoder | 2 | 1 | 2 | 2 | 2 | 4 | 1 |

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

## Project panel: import, bins, interpretation, proxies

Source: `areas/c1_ingest.md`. Tool: `tools/c1_ingest.py`.

| function | how captured | what it writes | tool command | status | proof files |
|---|---|---|---|---|---|
| import_media (mp4 video+audio, stereo/mono/4ch wav, prores, still, png alpha) | Premiere import, save, compare (`j1`..`j6`, `i1`, `i2`) | the import chain above | `c1_ingest.py add-media IN OUT --template ITEM --file WINPATH --local LOCALFILE [--bin BIN] [--frames N]` (clones the chain of a Premiere-made item of the same kind) | readback: clip written from a clip of another file opens online, plays frame 7 s of the new 10 s clip (mean colour equal to ffprobe/ffmpeg frame, mean abs diff 7.7/255 in a fine test pattern), `outPoint` = real duration. Also readback for mp4 (h264 4 s), stereo wav 3 s, mono wav 6 s, 4ch wav 4 s, still, ProRes 2 s, 7 frame sequence (all online, durations right). A template that does not match the file (mono AAC cloned from a stereo mp4) is corrected by Premiere on open (layout and channel objects rebuilt) | `t1_cloneB*`, `s3b.log.jsonl`, `v5*`, `y0*`, `s7.log.jsonl` |
| import_folder | `j8` | files of the folder as flat items in the target bin, no bin | same as import_media per file | readback (import itself by Premiere; file route = add-media per file) | `j8_folder.prproj` |
| import_image_sequence | `j7` | one item, `IsNumberedStills` | `add-media --template frame_001.png --file FIRSTFRAME --local FIRSTFRAME --frames N` | readback (7 frames: outPoint 0.2336 s) | `j7_seq`, `v5`, `s7.log.jsonl` |
| create_bin | `b1`, `b2` | BinProjectItem, parent container Item | `mkbin IN OUT --name N [--bin PARENT]` | readback (opened, bins listed, nested path `\BinX\BinB`) | `m7_smart.prproj`, `s8.log.jsonl` |
| rename_bin | `b3` | `ProjectItem/Name` | `rename IN OUT --item BIN --new N` | readback | same |
| rename_project_item | `b5` | `MasterClip/Name`, `ClipLoggingInfo/ClipName` (not `ProjectItem/Name`) | `rename` | readback (list shows new name) | same |
| move_item_to_bin / move_items_to_bin | `b4` | Item entry moves between containers; icon order renumbered | `move IN OUT --item ITEM --bin BIN` (`--bin` omitted = root; does not renumber `grid.order`: cosmetic) | readback (clipA inside BinB) | `m7_smart.prproj` |
| delete_project_item / delete_multiple_project_items / delete_bin | `delete_project_item` FAILED in Premiere ("still in the project", left the host in recovery); no Premiere-made twin | tool removes the item's whole chain, bin contents, smart-bin match entries; refuses when a timeline object refers into it | `delete IN OUT --item NAME` | readback (written file opens, items gone, SmartA remains) | `m9_delbin.prproj`, `s9.log.jsonl` |
| create_subclip | `b6`, `k8` (audio, video) | subclip chain above | `subclip IN OUT --template ITEM --name N --tin S --tout S` | readback: opens and lists; Premiere-made twin compared object by object, equal except ClipIDs. The subclip's own in/out are not readable through the MCP (item info reports the source's) | `n8_subaud`, `n8_subvid`, `m7_smart`, `s14.log.jsonl` |
| create_smart_bin | `b7` | SmartBinProjectItem + QueryDefinition | `smartbin IN OUT --name N --operand TEXT` | readback (bin listed) | `m7_smart.prproj` |
| set_override_frame_rate | `k1`, `k3d` | `IsFrameRateOverridden`, `OveriddenFrameRate`, source `OriginalDuration` | `interp IN OUT --item ITEM --fps F` | readback (23.976: frameRate 23.976, outPoint 10.427; 30: 30, 8.333) | `n1_interp`, `n3_fps30par`, `s10.log.jsonl` |
| set_override_pixel_aspect_ratio | `k2` | `OverriddenPAR`, `IsPAROverridden` | `interp --par N:D` | readback (1.33333) | `n3_fps30par` |
| set_footage_interpretation (field order, frame rate, ignore alpha) | `k3`, `k3b`, `k3c`, `k3d` | see above | `interp --field N --fps F --alphaoverride 0\|1` | readback (fieldType 0; ignoreAlpha true/false) | `n1_interp`, `n5_ov0`, `n5_ov1`, `s12.log.jsonl` |
| alpha channel mode (straight/premultiplied/invert) | no tool sets it | not captured | none | not possible (no setter in the MCP; `AlphaType` writes have no effect on readback) | `n4_*`, `s11.log.jsonl` |
| set_start_time | `k4` | `AlternateStart`, `UseAlternateStart` | `start IN OUT --item ITEM --start SEC` (also in `interp`) | unverified (written, opened as part of n1_interp, no tool reads the start time back) | `k4_start5.prproj` |
| manage_proxies attach / detach_proxy | `k5`, `k6` | see above | `proxy IN OUT --item ITEM --file WINPROXY --local LOCALPROXY` / `proxy IN OUT --item ITEM` | readback (hasProxy true + path; detach is byte identical to the base project) | `n2_proxy`, `s10.log.jsonl`, `k5_proxy`, `k6_noproxy` |
| refresh_media | `k7` | nothing | none | changes nothing in the file | `k6_noproxy` vs `k7_refresh` |
| set_offline | `o1_offline` (set_offline true, save) | `Media/OfflineReason 5` after `FileKey`; the AudioStream `ConformedAudioPath` and `PeakFilePath` are dropped; no Link Media dialog (screenshot taken) | `offline IN OUT --item ITEM --operand on` (`off` removes it) | readback: the written file opens with the item offline (`offline true`, path unchanged), no dialog. Back online: not captured (the `set_offline false` run was refused by the project guard because another agent changed the active project) | `o1_offline`, `o3_offline_byfile`, `s15.log.jsonl`, `s17.log.jsonl` |
| relink by file (change path) | `t2_relink` | `FilePath`, `ActualMediaFilePath`, `RelativePath`, `Title` of the Media objects; MediaFileHistory removed | `relink IN OUT --item ITEM --file WINPATH` | readback: item reports the new path, online, no dialog; Premiere re-probes the new file (`outPoint` 5, stream durations and `FileKey` rewritten on save); `OriginalDuration` and `MediaOutPoint` are not rewritten | `t2_relink`, `t2_relink_saved`, `s4b.log.jsonl` |
| relink_media | forbidden by the brief | | | not done | |
| set_project_scratch_disk / set_scratch_disk_path | not run (the brief forbids changing scratch disks through Premiere) | `ScratchDiskSettings/*Location0` | `scratch IN OUT --kind capturedvideo --file FOLDER` | unverified in Premiere; `get_project_scratch_disks` (reads the saved file) lists the written folder and Premiere opened the file | `n6b_scratch`, `s13.log.jsonl` |
| set_transcode_on_ingest | `n6c` | `IngestSettings/Enabled` + `MachineID` | `ingest IN OUT --ignorealpha 1` (sets Enabled; `--operand` sets Action) | unverified (no getter; written file not opened) | `n6c_ingest.prproj` |
| consolidate_duplicates, scene_edit_detection, import_sequences, import_fcp_xml, import_ae_comps, import_edl | not run | | | not done: out of the checked path (see Not done) | |
| consolidate_and_transfer | forbidden | | | not done | |

### Not done

- Interpretation: `alphaUsage` (straight / premultiplied) and `invertAlpha` have no setter in the MCP; cannot be captured. Colour space overrides (`inspect_project_item_av_metadata`) not touched. Audio channel mapping (`set_project_item_audio_channel_mapping`) is in c5_audio.
- Smart bin: only `Operator 0` / text operand captured; other operators and columns unverified. The tool lists matches by name only.
- Start time: no readback tool; only the Premiere-made file shows the fields.
- Scratch paths and ingest transcode: written by file, no value capture from a Premiere-made change (changing scratch disks is forbidden by the brief).
- Not run: a project whose media file is missing (Link Media dialog would block the shared Premiere): what Premiere writes for an unlinked path and how it opens it. Also `set_offline false` readback.
- Not run: `consolidate_duplicates`, `import_sequences` (copies sequences between projects), `import_fcp_xml`, `import_ae_comps`, `scene_edit_detection` (timeline), `relink_media` / `consolidate_and_transfer` (forbidden).
- Premiere-made image sequence with a different start number / frame rate option: only default (29.97 fps) captured.
- `import_folder` as a bin hierarchy (UI "Import folder" creates a bin): the MCP tool imports flat.
- FIXED (confirm by opening in Premiere): `c1_ingest.py` now starts an appended object on its own line, so `mkbin` and other c1 operations work after `c2a add-track` or `c5 add-fx`. Rule: every object must begin at line start (`\n\t<Tag`), or reference checks miss it.

## Sequences and tracks

Source: `areas/c2a_sequences_tracks.md`. Tool: `tools/c2a_sequences_tracks.py`.

Capture = Premiere via MCP, saves before/after. "tool" = `python3 tools/c2a_sequences_tracks.py <op> IN OUT [--seq NAME] ...`.

| function | captured | writes | tool | status | proof |
|---|---|---|---|---|---|
| create_sequence / create_sequence_from_preset | t1, e2, e3 | the 62-object set above, copied from a Premiere-made empty sequence; preset values are the ones the settings rows below change | `new-seq IN OUT --from TEMPLATE.prproj --name N` then settings ops | readback (F5: new sequence in an empty Premiere project; size, rate, 44.1 kHz, field, display, 5 audio tracks read back) and reproduced (class counts equal t1_before) | F5_newseq_script, F5_resaved, t1_before |
| create_sequence_from_clips | b0, c0 | same chain + clip items (c2b area for clips) | none (clips not covered) | not done | |
| duplicate_sequence | e1 | clone of CPI/MasterClip/Sequence tree (71 objects for a 2-clip sequence): new ids, new GUIDs for ObjectUID, ClipID, track and item `ID`, Node/ID on the new ClipProjectItem (+ Project `NextID`), no HSL patch props, no `MZ.SourceTrack*`, panner id block one lower | `dup-seq IN OUT --name N` | readback (F4: duplicate and duplicate of the duplicate open; tracks, names, lock, mute, in/zero read back) and reproduced (e1_dup) | F4_combo_script, F4_resaved |
| create_subsequence | g10 | same as duplicate (name `<seq>_Sub_01`); with no selection the whole sequence is copied; a range subset is not captured | `dup-seq` | reproduced for the whole-sequence case only | g10_subseq |
| delete_sequence | e4 | removes the item tree and the bin entry, Item indexes renumbered | `delete-seq IN OUT --seq N` (refuses when another object points into the tree, e.g. a nest) | reproduced (e4_del), not opened | |
| rename sequence (rename_project_item) | i1 | Sequence/Name, MasterClip/Name, ClipLoggingInfo/ClipName (ClipProjectItem/Name stays) | `rename-seq --seq OLD --name NEW` | reproduced (i1_ren); not opened | i0_dup, i1_ren |
| frame size | c8 | VideoTrackGroup FrameRect + matching item FrameRect | `set-frame-size --width --height` | readback (F5) | |
| frame rate | c9 | VideoTrackGroup FrameRate | `set-frame-rate --fps` | readback (F5: timebase 8467200000) | |
| pixel aspect ratio | c6 | MCP refuses ("Cannot set property videoPixelAspectRatio"); file field not captured. VideoClipTrackItem carries `PixelAspectRatio` `1,1` | none | not possible via MCP; unverified in file | |
| field type | c5 | VideoTrackGroup FieldType | `set-field-type --value 0|1` | readback (F5) | |
| audio sample rate | c7 | see table | `set-audio-rate --rate` | readback (F5: 44100) | |
| audio channel type (set_sequence_audio_settings channel_type) | SA_a..d in tests/c5_audio | see areas/c5_audio.md: AudioMixTrack `ChannelType` + every track's Panner class swapped (mono StereoToMonoPanProcessor, 5.1 StereoTo51PanProcessor, multichannel StereoTo16ChannelPanProcessor) + new track IDs | none | captured, not scripted | SA_a0..SA_d1 |
| display format | c4 | MZ.Sequence.VideoTimeDisplayFormat | `set-display --video --audio` | readback (F5: 104) | |
| start timecode / zero point | c3 | MZ.ZeroPoint | `set-zero-point --seconds` | readback (F4: 3600 s read back as inPoint 3600) | |
| sequence in / out | c1 | MZ.InPoint, MZ.OutPoint | `set-in-out --in --out | --clear` | reproduced; F4 wrote 1..4 s and the file re-saved by Premiere kept 254016000000 / 1016064000000 | |
| clear sequence in/out | none new | removes the two properties | `set-in-out --clear` | unverified | |
| work area | c3 (side effect of set_work_area) | MZ.WorkInPoint / WorkOutPoint | `set-work-area --in --out` | reproduced; bar enabled flag not located | |
| add_track / add_tracks (video, stereo, mono, 5.1) | t1, g3, g4, g5 | track + (audio: chain, panner, fader, meter, 3 params) + group Tracks entry + NextTrackID + Inlet source | `add-track --kind video|audio [--type stereo|mono|51] [--count N] [--name]` | readback (F4: mono audio and video track added by file and listed with name); stereo/mono/5.1 reproduced against Premiere output | F4, t1_tracks, g3_mono, g4_51 |
| delete_track | g7, g8 | track objects removed, group list, inlet and `Index` renumbered, NextTrackID unchanged | `delete-track --kind --track` (empty track only) | readback (F4: video track deleted, 3 tracks listed), reproduced (g7, g8) | |
| rename_track | b1 | MZ.TrackName | `rename-track` | readback (F4: "Dialog", "Top") | |
| lock_track | b2 | `IsLocked` true | `lock-track --value` | readback (F4: isLocked true) | |
| mute audio track | b3 | AudioFader Mute | `mute-track --kind audio` | readback (F4: isMuted true) | |
| toggle_track_visibility | b4 | VideoClipTrack `IsMuted` true | `hide-track --kind video` | readback (F6: list_sequence_tracks isMuted true on Video 2) | F6_states_script |
| set_target_track / set_all_tracks_targeted | b5 | MZ.TrackTargeted 1/0 on every track of the kind (exclusive) | `target-track --value` (one track; the exclusive part is the caller's) | reproduced for the property; readback inconclusive (F6: get_target_tracks answered for another project's active sequence) | |
| set_track_states solo | g6 | MCP: solo not supported (no API) | none | not possible | |
| set_item_in_out / clear_item_in_out | g1, g2 | InPoint/OutPoint on the item's master Video/AudioClips | `set-item-in-out --item NAME --in --out | --clear` | readback for set (F6: get_project_item_info inPoint 1, outPoint 3); clear reproduced | F6_states_script |
| set_source_in_out | g9 | MCP refused (no source loaded); source monitor state | none | not possible without a loaded source | |
| nest_clips | MCP: unavailable on CEP. The nested clip is made by `add_to_timeline` of the inner sequence (name) into another sequence: N_2nest (clip pair video A + audio, node ids 000f4244/5) | structure documented above | none | not possible as a server call; the add-sequence-as-clip form captured | N_2nest |
| unnest_sequence | sN step 9 | REFUSED by the server: "Legacy CEP cannot atomically unnest linked video and audio references. No clips were changed" (a nest holds linked video+audio; the refusal tripped the recovery flag) | none | not possible via the server for a linked nest; by file it would remove the nest clip pair and place the inner clips (unverified, not written) | |
| create_sequence_checkpoint | not run | a `[checkpoint]` duplicate | `dup-seq --name "[checkpoint] X"` expected | unverified | |

### Not done

- Pixel aspect ratio of a sequence (field not found: needs a DV preset sequence from create_sequence_from_preset and a compare).
- Audio channel type of a sequence (mono / 5.1 master), work area bar enabled flag, lower field order value.
- Nest / unnest / subsequence of a range: needs clips; belongs with c2b.
- create_sequence_from_clips with new clips (c2b/c1).
- Premiere 2027 behaviour (this run used 26.5.3).

## Cut editing: clips on the timeline

Source: `areas/c2b_cut_editing.md`. Tool: `tools/c2b_cut_editing.py`.

Status: readback = Premiere opened a file written by the tool and listed the value; render = measured in an AME export; structure = the tool's output has the same objects and fields as the Premiere-made after-file (prproj_compare), not opened; unverified = written, not opened.

| function | how captured | what it writes | tool command | status | proof files |
|---|---|---|---|---|---|
| place (add to timeline / overwrite / insert) | `add_to_timeline`, B1_empty -> B2_a -> B3_ab | 11 objects + Link per clip (see Objects), track lists, sequence source OriginalDuration | `place IN OUT --master NAME --start S [--vtrack N --atrack N --in S --out-s S]` | readback (Q3: V1+V2, A1+A2, 3 clips, trimmed source in 1 s, listed at the right times, each V/A pair reported "linked") and render (export 1-4 s of Q3: picture = burned-in source time 1.0 s at export 0 s, 3.0 s at 2 s; 1 kHz tone at source level, 3.00 s). Same objects as Premiere's (B3_ab vs P2b: only IDs/GUIDs differ) | B3_ab, P2b, Q3, xq3.mp4, re1.jsonl |
| move in time | `move_clip` (B3_ab -> M1_move) | Start/End of THAT item only (its linked partner does not move); OriginalDuration | `move IN OUT --clip ID (--to S/--by S) [--no-linked]` | readback + render (W8: second half of a split moved to 12 s) | M1_move, W8, xw8.mp4 |
| move to another track | `move_clip_to_track` (M2_movetrack) | item leaves the old track list, joins the new one; the Link object is DELETED (entry + object) | `move ... --track N` (tool keeps the Link; Premiere's tool drops it) | structure; not opened | M2_movetrack |
| trim (in / out) | server `trim_clip` and `set_clip_duration` fail here ("physical media duration could not be verified": no ffprobe on the Windows host); derived from split | per-use clip InPoint/OutPoint (ticks) and item Start/End; with anchor start the end follows | `trim IN OUT --clip ID [--in-by S] [--out-by S] [--anchor start/end]` | readback (Q3 in = 1 s, W8 out -1 s) + render (Q3 in = 1 s) | Q3, W8, xq3.mp4 |
| rename | `rename_clip` (M3_rename) | `SubClip/Name` of the item only | `rename IN OUT --clip ID --name T` | readback (W8: video clip listed as renamed_by_file) | M3_rename, W8 |
| enable / disable | `enable_disable_clip` (M4_disable) | `ClipTrackItem/IsMuted` true after SubClip; enabled = element absent (audio item: same place, unverified) | `enable IN OUT --clip ID --off/--on` | readback (V_W8: get_full_clip_info `enabled` false for the clip written with IsMuted) | M4_disable, W8 |
| split (razor) | `split_clip` (S1_split_v), `razor_all_tracks` (S2_razor) | first part keeps the original objects (End, OutPoint cut); second part = new item + SubClip + per-use clip (InPoint = in + offset, new ClipID) + chain; razor on a linked V+A pair also creates a new Link for the second parts; split on ONE track only leaves the first part's Link and gives the second part none (tool: `--no-linked`) | `split IN OUT --clip ID --at S` | readback + render (W8: B split at 10 s, second half in 4 s, shown at the right place; digits 4 and 6 of the source picture appear at export 0 s and 2.9 s) | S1_split_v, S2_razor, W8, xw8.mp4 |
| ripple delete / remove | `ripple_delete` (S3_rippledel) | deletes item, SubClip, per-use clip, SecondaryContents, chain, the Link and track-list entries of the family; later items on the tracks shift earlier by the length. `remove_from_timeline` (no ripple, S6_remove / S6b_remove_nolink): removes the named item and its linked partner (`include_linked` false: only the named item; the Link is deleted) and leaves the gap; same objects as `delete` without `--ripple` | `delete IN OUT --clip ID [--ripple]` | readback + render (W8: first half deleted, rest moved to 8 s) | S3_rippledel, W8 |
| lift / extract | `lift_selection`, `extract_selection` with sequence in 1 s / out 3 s (X1_lift, X2_extract) | = split at in and out on the targeted tracks (V1, A1-A4), delete the pieces inside (family), extract also shifts later items left; links of the surviving halves: new Link for the second pieces | `lift` / `extract IN OUT --from S --to S` | readback (V_T_lift / V_T_ext: items listed at 0-1 and 3-5 s, extract: 0-1, 1-3, B at 4 s; same as Premiere's X1/X2) | X1_lift, X2_extract, T_lift, T_ext |
| unlink | `unlink_selection` (L1_unlink) | deletes the Link object and its list entry; nothing else | `unlink IN OUT --clip ID` | structure; not opened | L1_unlink |
| link | `link_selection` on L1_unlink -> L2_link | recreates a Link object (same shape as B3_ab: 159 objects, same classes) | `link IN OUT --clip ID --clip ID2` | structure (same as Premiere's) | L1_unlink, L2_link |
| duplicate | `duplicate_clip` (D1_dup) | new V+A items on the free tracks above, new Link, new Node IDs, ClipIDs, item GUID. The server's tool also writes InPoint/OutPoint on the MASTER clip streams (its temporary marks): not needed | `duplicate IN OUT --clip ID --to S [--vtrack N --atrack N]` | readback (W8: copy at 20 s on V2/A2, linked pair) | D1_dup, W8 |
| replace | `replace_clip` with a video-only item (X3_replace) | delete + overwrite: a NEW track item (new Node ID) with SubClip -> new MasterClip + Name = new clip name, new per-use clip on the new clip's source; the old Link is gone; the audio partner stays | `replace IN OUT --clip ID --master NAME [--in S]` | readback (V_Z2: V1 clip listed as still_1080.png at the same span) | X3_replace, Z2 |
| slip / slide / roll | server tools need ffprobe: fail, nothing applied (and leave the server in HOST_RECOVERY_REQUIRED, avoid) | slip: per-use InPoint and OutPoint shift, Start/End unchanged. roll: End of clip and Start of the next move, InPoint of the next and OutPoint of the clip move. slide: clip Start/End move, previous End/OutPoint and next Start/InPoint follow | `slip` / `roll` / `slide IN OUT --clip ID --by S` | readback (V_T_slip: 6-10 s with source 1-5; V_T_roll: 6-9 / 9-16, next source in 3; V_Y2 slide: 6-11 src 0-5, 11-14 src 4-7, 14-16 src 8-10). Not rendered | T_slip, T_roll, Y2 |
| speed / reverse | server tools unavailable by design. Captured with `import_fcp_xml` (Time Remap filter), XML built so In/Out/End are consistent (SP2_*) | per-use VideoClip and AudioClip: `Clip/PlaybackSpeed` after ClipID (2 = 200 percent, 0.5, -1 = reverse at 100 percent). In/Out stay source ticks; timeline length End - Start = |Out - In| / |speed| (n200: src 0-4 s -> 2 s; n50: 8 s; n200in: src 2-6 s at start 1 s -> 1-3 s). Reverse: negative speed with InPoint = source end, OutPoint = source start (In > Out). The import also put PlaybackSpeed on the master-level clips (not needed for readback) | `speed IN OUT --clip ID --percent P` (negative = reverse, `--keep-order` leaves In < Out) | positive speed: readback (get_clip_speed 2 and 0.5, clip lengths 2 s and 8 s) + render (200 percent export: burned-in source time 0.08 / 2.00 / 3.80 s at export 0.04 / 1.0 / 1.9 s, 2.00 s long). REVERSE: readback gives speed -1 / -2 (`reversed` false), but the EXPORT IS BLACK AND SILENT for both In > Out and In < Out: the layout Premiere needs for a rendering reverse is unknown (UI-made reverse not capturable here). Do not use negative speed | SP2_*, SA2, SA5, SAr, SAr2, SAr3 |
| freeze frame | server `freeze_frame` / `create_source_freeze_frame` decode with ffmpeg, absent on the Windows host; result would be an imported still, not a clip property | | | not possible here (and belongs to import) | |
| poster frame | server `set_poster_frame` unavailable by design | the field is `VideoClip/PosterFrame` (0 in files written by the FCP import); units unknown | | not possible via the server; unverified | SPD_s200 |
| clip duration | `set_clip_duration` fails (no ffprobe) | = trim out (see trim) | `trim --out-by` | see trim | |
| paste attributes | `set_clip_properties` scale 50 on A, then `paste_clip_attributes` A -> B (P0_scaled -> P1_pasted) | the target's default VideoComponentChain loses DefaultMotion / DefaultMotionComponentID and gains `Components` with a materialised Motion VideoFilterComponent (AE.ADBE Motion, 11 params, ID 1) and Opacity, params copied. Component content belongs to the effects areas | none (not written by this tool) | structure only | P0_scaled, P1_pasted |

### Not done

- Reverse that renders: a negative PlaybackSpeed with swapped or unswapped In / Out exports black and silent. Needs a Premiere-made reverse (UI) to copy; the server cannot make one.
- Speed other than constant, speed on a clip with keyframes or effects, audio pitch settings (`AudioTimeScalerSettings`, see premiere.md).
- Mono audio source on a stereo track, nested sequences, clips with effects (split / duplicate clone components; carriers become references: untested), transitions on cut edges, multichannel recorder files.
- Freeze frame, poster frame (field `VideoClip/PosterFrame`, units unknown), trim / slip / roll / slide through the server (no ffprobe on the host: not possible); the file forms are read back from tool-written files only.
- Edit decisions the tool takes that Premiere's tools do not: move keeps the Link when changing track; move, trim and speed follow the linked partner.
- Server rule: a failed edit call can leave HOST_RECOVERY_REQUIRED for all callers; never acknowledge it from an agent.

## Video effects, keyframes, transitions

Source: `areas/c9_video_effects.md`. Tool: `tools/c9_video_effects.py`.

| function | how captured | what it writes | tool command | status | proof files |
|---|---|---|---|---|---|
| set_clip_position, set_clip_scale (uniform), set_scale_width_height, set_uniform_scale, set_clip_rotation, set_clip_anchor_point, set_anti_alias_quality | set_clip_scale/position through ppro_mcp, save_project_as, prproj_compare | Motion component materialised (chain flags removed), StartKeyframe values | `c9_video_effects.py motion IN OUT --clip C --position X,Y --scale S [--scale-width W --uniform false --rotation D --anchor X,Y --antiflicker V] --seed SEED` (seed = a project that has a Motion component, e.g. m1.prproj) | Position/Scale: render + readback (file written by tool == Premiere's file except MasterClipChangeVersion; e_m2.prproj opened, values read back, frame measured). Rotation, anchor, scale width, uniform, anti-flicker: written by same code path, unverified | m1.prproj, e_m2.prproj, t_m.prproj, f_e_m2 |
| set_clip_opacity | same | Opacity component, param 0 | `opacity IN OUT --clip C --value P --seed SEED` | render (alpha 128 at 50) + readback | o1.prproj, e_c2.prproj |
| set_blend_mode | same | Opacity param 1 = index | `blend IN OUT --clip C --mode Multiply --seed SEED` | readback (value 17/18 equals Premiere's). render of a blend: not done | o1/o2.prproj, e_c2 |
| crop_clip | same | new component Crop (MatchName AE.ADBE AECrop), params as above | `crop IN OUT --clip C --left P ... --seed SEED` (seed needs a Crop component, o3.prproj) | render + readback (e_c2: bbox exact, Premiere read Crop 25/0/25/50) | o3.prproj, e_c2.prproj |
| add_keyframe, get_keyframes (Scale, Position, Rotation, Opacity) | add_keyframe through MCP, save_project_as | IsTimeVarying + Keyframes | `keys IN OUT --clip C --fx Motion --param Scale --key SEC:VALUE[:linear\|hold\|bezier] ...` (points: `SEC:X:Y:interp`) | render + readback for Scale, Position, Opacity (keys by file f2.prproj: alpha 75 / 50 percent at 1 s / 2 s; under Multiply blend alpha stayed 254, blend composites differently), Rotation: written, unverified | k1..k3.prproj, e_k4.prproj, t1b.prproj, f_t1b_* |
| set_keyframe_interpolation | MCP linear->hold->bezier, saves | TYPE field 0 / 4 / 5 and slope/influence of the key | `keys ... :hold` | hold render-verified (e_k4); bezier text only | k1, k2, k3.prproj |
| remove_keyframe, remove_keyframe_range | not captured | removes entries from `Keyframes` | none | unverified | |
| apply_effect (126 effects) | batches of 18 on clips of inv.prproj | one `VideoFilterComponent` + params at chain Index 0 (newest first) | `add-effect IN OUT --clip C --fx NAME --seed inv_full.prproj [--set PARAM=VALUE]` | render + readback for four effects added by file to c3.prproj (f2.prproj): Invert (output == 255 - source, mean diff 0.0), Black & White (R=G=B), Horizontal Flip (output == mirrored source, diff 0.0), Gaussian Blur Amount=60 (horizontal gradient 0.70 -> 0.39); Premiere listed each by name; Opacity keys 100->0 over 4 s on the blurred clip rendered alpha 75 percent at 1 s and 50 percent at 2 s of the clip. Other effects: written by the same path, unverified | inv_full.prproj (seed), video_effects.json, c3.prproj, f2.prproj, s10.jsonl |
| remove_effect, remove_effect_by_name, remove_all_effects | not captured | component and params removed, Index renumbered | `remove-effect IN OUT --clip C --fx NAME` | unverified | |
| copy_effects_between_clips, copy_effect_values | not captured | same as add-effect + values | add-effect then set | unverified | |
| list_available_effects / transitions | MCP | none (reads the catalogue: 150 video effects incl. duplicates, 157 transitions incl. duplicates) | | changes nothing | list_available_*.json |
| add_transition, add_transition_to_clip, batch_add_transitions | 123 add_transition calls at 5 s cuts of 5 s clips, duration 1 s; twin t2_pm.prproj (red 5 s + blue, Cross Dissolve 1 s) | `VideoTransitionTrackItem` + Head/TailTransition refs + entry in the track's `TransitionItems` | `transition IN OUT --seed trn.prproj --fx NAME --clip OUTCLIP --track INCLIP [--duration S]` (trn.prproj holds the 123 transitions; seed with transitions is not in seeds/) | render: Cross Dissolve by file (t2_file.prproj) = Premiere-made twin at all 5 sample times (centre pixel R,B at 4.6/4.8/5.02/5.2/5.4 s: 255,0 / 214,56 / 137,131 / 59,205 / 5,255, identical to t2_pm). Inset by file: pixel at 5.02 s red where the untouched cut shows blue = transition effective. Other transitions: same code path, unverified; durations other than 1 s at 25 fps: Alignment offset unverified | t2_base/t2_pm/t2_file/t2_file_inset.prproj, g_pm_*.png, g_t2_file*_*.png, tr1..tr3.json |
| remove_transition | not captured | removes object, Head/TailTransition and the TransitionItems entry | none | unverified | |
| reverse speed (speed_change reverse) | server speed tool not called; c2b import with Time Remap reverse gave speed -1 and black; variants of In/Out/speed/PlayBackwards written by file and rendered (export_frame, frame identified by matching against source frames) | per-use VideoClip and AudioClip: `PlaybackSpeed` = +speed and `PlayBackwards` true; InPoint/OutPoint are positions on the reversed media | `reverse IN OUT --clip TRACKITEM [--speed S]` (once for the video, once for the audio item) | video render: t=1 s -> source 2.96 s, t=3 s -> 0.96 s for a source range 4 s..0 (rv_av.prproj); speed 2 and In/Out inside the media verified (rvG, rvH). Audio item: written, not rendered (unverified) | rvA..rvH.prproj, rv_av.prproj, rv2..rv6.json |
| Time Remapping (keyframes) | FCP XML import with Time Remap graphdict keyframes, saved by Premiere (tm1.prproj) | `VideoClip/Clip/TimeRemapping` -> `TimeRemapping` -> `TimeComponentParam` Speed | `remap IN OUT --clip TRACKITEM --key TIMELINE_SEC:SOURCE_SEC ...` | render: keys 0:0 2:1 3:5 (timeline s : source s) by file (tm_tool.prproj) and the Premiere-made twin (tm1.prproj) both show source 0.48 s at t=1 s and 2.92 s at t=2.5 s (identical frames). Audio is not remapped (unverified) | tm1.xml, tm1.prproj, tm_tool.prproj, g_tm*.png |
| set_frame_blend, set_time_interpolation | MCP set_frame_blend true, set_time_interpolation 2, save_project_as, compare | `<TimeInterpolationType>` in the per-use VideoClip (1 = frame blending, 2 = optical flow, absent = frame sampling) | `interp IN OUT --clip TRACKITEM --mode 0\|1\|2` | render on a 50 percent speed clip: sampling shows pure source frames (distance 10.3 to the nearest frame); with 1 and 2 the half-frame positions (t 0.04 s, 1.02 s) fit a 50/50 blend of the two neighbouring frames (10.8 / 11.2) better than any single frame (11.7). Flag only (Premiere reads no value back) | fb_0/1/2.prproj, sl0/1/2.prproj, g_sl*.png |
| Lumetri Color, plain params | apply by file (add-effect), render and get_effect_properties | `StartKeyframe` of the plain params (Temperature, Tint, Saturation, Exposure, Contrast, Highlights, Shadows, Whites, Blacks, ...) | `add-effect IN OUT --clip C --fx "Lumetri Color" --set Exposure=-2 --set Saturation=0 --set Contrast=40` (first param of that name: Saturation 16 = Basic) | render + readback: Exposure -2, Saturation 0, Contrast 40 read back by Premiere; magenta pixel (255,34,255) became grey (91,91,91) | lm_exp.prproj, g_lm_10.png |
| apply_lut (LUT file assignment) | Premiere's tool refuses ("cannot apply a LUT file") | Lumetri Input LUT / LUTAsset (ArbVideoComponentParam blobs) | none | not possible: no Premiere-made LUT reference can be produced without the UI (Lumetri > Creative > Look > Browse), the blob layout is unknown | lm1.jsonl |
| add_adjustment_layer | MCP: refused ("No supported adjustment-layer API found") | an adjustment layer is a project item, not captured | none | not possible without a Premiere-made reference (none in any project here) | fb1.jsonl |
| color_correct, set_scale_to_frame_size, stabilize_clip, auto_reframe_sequence | not captured | | | not done (see below) | |
| Lumetri Color, Warp Stabilizer | Lumetri in inventory (blob params) | | | captured in inventory only | video_effects.json |

### Not done

- Rotation / anchor / uniform-scale / scale-width / anti-flicker render proof; bezier look; keys on a trimmed clip (in point offset).
- Parameter names: all 126 effects have API names/defaults merged except Black & White, Horizontal Flip, Vertical Flip, which have no parameters (API lists none).
- Transitions other than Cross Dissolve and Inset, and non-1 s durations: unverified. Audio of a reversed clip: not rendered. Adjustment layer, LUT file assignment, scale to frame size, stabiliser, auto reframe, color_correct, remove_* functions: not done (reasons in the table).

## Audio: effects from a template, transitions, mute, ducking

Source: `areas/c5_audio.md`. Tool: `tools/c5_audio.py`.

| function | captured how | what it writes | tool command | status | proof files |
|---|---|---|---|---|---|
| apply_audio_effect (14 effects) | s5.json | explicit chain + component per effect with full blob | n/a (Premiere) | captured | T6.prproj = templates/fx_templates.prproj |
| set_effect_property (audio) | s5.json | blob float + CurrentValue as in AGENTS.md | `fxcodec.py set` | captured, known | T6.prproj |
| add effect from template to a clip straight from Premiere | TG.prproj (Premiere-made, one noise clip) + template | materialised explicit chain + cloned component(s) | `c5_audio.py add-fx IN OUT --clip ID --fx peq --units --set 'EQ Band 3 Center Frequency=1000' --set 'EQ Band 3 Gain=-12'` | RENDER + readback: Premiere lists "Parametric Equalizer", Band 3 Gain reads 0.375, centre 0.0409; export vs source noise: -11.94 dB at 1 kHz, -0.35 dB at 100-200 Hz, -3.7 dB at 400-600 and 1.9-2.1 kHz (Q 1), left = right (no gain error) | TG_peqD.prproj |
| the same for 12 effect types in one chain (peq geq dynamics dynproc limiter highpass lowpass deesser multiband denoise dereverb vocalenhancer) | loop of add-fx | 12 components | add-fx x12 | readback: all 14 components listed; values read back: PEQ gain 0.375, GEQ band 6 0.55, DynProc output 0.55, Limiter -20 dB -> 0.8, Highpass 0.1, Lowpass 0.9, DeEsser -40 dB -> 0.5, Multiband +6 dB -> 0.667, DeNoise 0.5, DeReverb 0.5, Vocal Enhancer 1. Render of each not run | TG_allD.prproj |
| `fxcodec.py add` on such a clip | TG_peq (first try) | orphan component | | NOT working: effect not found by Premiere | |
| Audio transitions, one-sided, Constant Power / Constant Gain / Exponential Fade | `add_audio_transition_to_clip` start/end on the clips of a track, save before/after (sT.json, TR_before/TR_after) | AudioTransitionTrackItem (fields below), clip HeadTransition/TailTransition, track TransitionItems | `c5_audio.py fade IN OUT --clip ID --side head|tail --type "Constant Gain" --seconds 2` | RENDER: head Exponential Fade 1 s gain 0.014/0.059/0.184/0.486/0.959 at 0.1/0.3/0.55/0.8/1.0 s (strongly convex); tail Constant Gain 2 s = linear (0.925/0.725/0.475/0.225 at centres 8.15/8.55/9.05/9.55 s); file written by c5_audio.py, opened in Premiere, exported. Constant Power by prproj_edit (earlier job) | TR_after.prproj, FD2.prproj |
| Audio transitions, between two adjacent clips (`add_audio_transition`) | TT_before -> TT_after: 6 adjacent 10 s clips on A1, cuts at 10/20/30 s, Constant Gain 1 s / Exponential Fade 2 s / Constant Power 1 s | ONE AudioTransitionTrackItem per cut, stored as a HEAD transition of the INCOMING clip only: Start = cut, End = cut + duration (the server's crossfade is start-aligned at the cut, extends into the incoming clip), Alignment 0, HasIncomingClip true, HasOutgoingClip false, `Node/ID` present (project NextID +1 each), FadeShapeType/Value as in the one-sided rows; outgoing clip gets NO TailTransition; the track lists the item under TransitionItems. Premiere does not store a symmetric two-sided record for this call | `c5_audio.py fade IN OUT --clip INCOMING_ID --side head --type T --seconds S` (same object; compare TT_after vs TT_script: only Node/ID and child order differ) | READBACK: TT_script (written by `c5_audio.py fade` x3 on a Premiere-made file) opened in Premiere; `get_track_info` audio track 0 lists transitions 10-11 s, 20-22 s, 30-31 s (= TT_after); `get_full_sequence_info` shows no audio transitions even for Premiere's own file, use get_track_info. Render of the two-clip crossfade not run | TT_before, TT_after, TT_script |
| Clip pan (set_clip_pan) | stereo WAV clip on A1, mono WAV clip on A2 (tracks are stereo, from the default preset) | nothing | | NOT POSSIBLE via the server: both calls answered "Audio clip does not expose a writable Balance or Pan property (checked Panner, Channel Volume, and other audio components)." and each refusal leaves an unknown outcome that trips host recovery. Not tried: mono track type (the default preset has none). No stored form of a clip pan has ever been seen | PAN_before.prproj |
| add_audio_keyframes | not called | | | not called: documented in the notes as failing ("Unreadable key storage") and a failure trips host recovery; level keyframes by file are done by `fxcodec.py keys` (verified) | |
| adjust_audio_levels | s M: M_s0 -> M_s1_level | explicit Volume Stereo (ID 1) + Channel Volume Stereo (ID 2), Default* removed, Level linear (-6 dB = 0.0891) | `fxcodec.py level --db` (already verified: render, readback) | changes what fxcodec level writes; no new tool | M_s0, M_s1_level |
| mute_track | M_s1_level -> M_s2_mute | track chain AudioFader param `Mute` (Index 1): `<StartKeyframe>-91445760000000000,true,0,0,0,0,0,0</StartKeyframe><CurrentValue>true</CurrentValue>` before `<Name>Mute</Name>`; unmuted = Name + RangeLocked only | `c5_audio.py mute-track IN OUT --track 0 --mute true` | RENDER + readback: output of the file-muted project is digital silence (max sample 0.0); Premiere's get_track_info reads isMuted true. The file written from M_s1_level equals Premiere's own M_s2_mute (prproj_compare: only MasterClipChangeVersion differs) | MT1.prproj, TGm.prproj |
| setup_ducking | sD.json D_s0 -> D_s1 | Level keyframes: keys (0, base), (start - fade, base), (start, ducked), (end, ducked), (end + fade, base), (clip end, base); fade default 0.2 s | `c5_audio.py duck IN OUT --clip ID --window 2:4:-12 --length 10 [--fade 0.2]` | key ticks identical to the server's, values equal to float32 (D_s1 vs D_duck); Premiere keyframe storage readback by the server; render of keyframes = fxcodec keys (verified, decode5). Not opened in Premiere for this file: unverified for D_duck | D_s1.prproj, D_duck.prproj |
| set_sequence_audio_settings (sample_rate 44100; channel_type) | M_s2_mute -> M_s3_seqaudio (rate); SA_x0 -> SA_x1 for channel_type 0 mono / 2 5.1 / 3 multichannel / 1 stereo, sequence with one stereo clip on A1 | rate: AudioTrackGroup FrameRate 5292000 -> 5760000 (ticks per sample = 254016000000 / rate) plus `<FrameRate>` in each AudioClipTrack, track chains, AudioFader/AudioMeter (see c2a). Channel type: sequence master `AudioMixTrack` gets `<ChannelType>N</ChannelType>` (0 mono, 2 5.1, 3 multichannel; stereo 1 writes nothing); EVERY audio track's Panner is replaced: mono -> StereoToMonoPanProcessor (ClassID 5b61de81-eef0-11d5-abc4-c1cf9c9e1f30, OutputAudioChannelLayout [{channellabel 0}]), 5.1 -> StereoTo51PanProcessor (52454000-efca-11d5-abc4-c1cf8f1e2ca0, 4 params Left-Right / Front-Rear / Center % / LFE dB, output labels 100..105), multichannel -> StereoTo16ChannelPanProcessor (1a356806-5dc5-4e2f-914c-d8353e1a6581 v2); each track gets a new track ID (2..5 -> 6..9, `NextTrackID` +4); in the mono case the clip's AudioClip layout becomes [{channellabel 0}], tracks are re-indexed and a SecondaryContent disappears | none (rate and channel type captured only; the panner swap and re-indexing are not scripted) | server readback: inspect_sequence_av_settings channelType 0/2/3/1, sampleRateHz; file not opened | M_s3_seqaudio, SA_a0..SA_d1 |
| set_project_item_audio_channel_mapping | M_s3 -> M_s4_chmap | NOTHING: 0 objects differ; the server answers accepted, verified false, appliedSourceChannelIndex null ("documented API does not expose a per-channel getter") | | changes nothing in the file (the effective way is the per-use clip mapping by `fxcodec.py chanmap`, verified) | M_s4_chmap |
| create_bars_and_tone | M_s4 -> M_s5_bars | ClipProjectItem "Bars and Tone" in the root bin + MasterClip (VideoClip + AudioClip, 2 SecondaryContent) + Media (ClassID 7a5c103e, FilePath/ActualMediaFilePath `1111577171`, ImplementationID 42008e7a-de6f-4270-96de-7e287abb9b4b, Infinite true, ConformedAudioRate 5292000) + 11 volume-like params | none | captured only (not scripted, not opened) | M_s5_bars |

### Not done

- (resolved) BLOCKED at the end of session 2: every Premiere write call (open_project, export_sequence) answered HOST_RECOVERY_REQUIRED for five retries three minutes apart (about 15 min, twice); the review step belongs to the lead. The open_project then ran against a different project (the clip list showed other node ids), so the template readback of TG_peqB/TG_allB was NOT obtained. Items 1 (readback + export of add-fx), 2 (clip pan: sP.json ready), 3 (transition types: sT.json ready) and 4 are still open; step files are in tests/c5_audio/, run with `./run.sh sP.json`.
- Not scripted: sequence audio settings (FrameRate placement), bars and tone, two-sided audio transitions (the server refused: my test clips were not adjacent on one track), clip pan (not possible).
- Premiere readback of files written by `c5_audio.py fade` and `duck` (opened and exported is done for fade; duck not opened).
- Enhance Speech template: not creatable through the server; `fxcodec.py enhance` still has no template.
- Premiere readback of a file written by `c5_audio.py fade` (opened; export measured; list of the transition by a read tool not done).
- FIXED (open the outputs in Premiere to confirm): `fxcodec.py add` on a chain without `<Components Version="1">` now calls `c5_audio.materialize` first; the result matches `c5_audio.py add-fx`.
- FIXED: `fxcodec.py list` prints "factory defaults" for blobs with `FactoryPreset` and no ParamList (blob column shows `factory`).
- Enhance Speech template: not creatable through the server.

- Reads on a shared Premiere answer for the ACTIVE sequence of the active project: after `open_project` call `set_active_sequence` and check the name in the answer (one readback returned another agent's sequence).

## Graphics, titles, captions

Source: `areas/c7_graphics_captions.md`. Tool: `tools/c7_graphics_captions.py`.

| function | how it was captured | what it writes | tool command that reproduces it | status | proof files |
|---|---|---|---|---|---|
| add_title (text) | add_title "Alpha" / "Hello there wide world" on V2, base saved before and after | a 34-object graphic on the track (see Objects); text in the Source Text blob | `c7_graphics_captions.py title IN OUT --text T [--start S --dur D --track N --seq NAME]` | render (b3, d3: Premiere opened, rendered, re-saved; two lines with `\n`) | t_alpha.prproj, b3.prproj, d3.prproj |
| add_title: text content | same, plus JSON and FlatBuffer blob edits | `mText` (JSON) or the string (FlatBuffer) | `title --text`, `set-text IN OUT [--clip OID] --text T` | render (FlatBuffer: x5_f.png; JSON: w2_json.png; same-length: w1_bravo.png) | w1_bravo.png, w2_small.png, x5_f.png |
| add_title: font | not capturable (the MCP refuses font_family on Premiere templates) | JSON `mFontName` (PostScript name) | `title --font PSNAME` | render: ArialMT, Arial-BoldMT (sans, bold visible in b3_f1/b3_f2, d3_f2); MyriadPro-Regular default | b3.prproj, b3_f1.png, b3_f2.png, d3_f2.png |
| add_title: font size | font_size refused by the MCP | JSON `mFontSize` | `title --size S` | render: 150 (w2); 40 and 200 (d3: cap height 57 px for 40, bold 200 spans 1373 px width in a 3840 frame) | w2_small.png, d3_f1.png, d3_f2.png |
| add_title: fill colour | fill_color refused (needs an exposed MGT control) | JSON `mFillColor` 0xRRGGBB | `title --color RRGGBB` | render (w2: 255 = blue) | w2_small.png |
| add_title: stroke | n/a | JSON `mStrokeVisible`, `mStrokeColor` (0xRRGGBB, 0 = black allowed), `mStrokeWidth` | `title --stroke RRGGBB --stroke-width W` | render: black stroke width 10 on yellow size 150: 84121 black pixels around the fill (d3_f0.png); width 1 gave a thin white line (the earlier black request was written as white by a bug, fixed) | d3.prproj, d3_f0.png |
| add_title: position | position is the Text component Position param | `PointComponentParam` Position `X:Y` (0..1 of frame) | `title --x X --y Y` | render: with left alignment x 0.1 puts the text's left edge at 0.104 of the frame width; right alignment x 0.9 puts the right edge at 0.899; y 0.2 puts size 40 text centred at 0.187 of the height (b3, d3) | b3_f0.png, b3_f1.png, d3_f1.png |
| add_title: alignment | MCP refuses `align` | JSON `mAlignment` 0 left / 1 right / 2 centre | `title --align left|center|right` | render: left and right anchor at Position x as above; centre centred (b3) | b3.prproj, b3_f0..2.png |
| add_title: duration / start | `duration_seconds`, `start_seconds` | `TrackItem/Start`, `End`; per-use VideoClip `OutPoint` = `InPoint` + duration | `title --start S --dur D` | render (x3 frames at 1.0/2.5/4.0 s show the right captions); the MCP reports duration verified | x3_f0..2.png |
| add_text_overlay | MCP: "Unavailable: Premiere exposes no API to create caption clips from raw text" | nothing (the tool is a stub) | none | changes nothing | s_*.json |
| shapes (Essential Graphics rectangle) | cloned from a stock title that contains a Shape (Classic Lower Third Two Lines); the MCP has no shape tool | `AE.ADBE Shape` component with Path and Appearance blobs; Position = top-left corner as a fraction of the frame; size in frame px; fill, stroke colour and width | `shape IN OUT --w PX --h PX --fill RRGGBB --stroke RRGGBB --stroke-width PX --x --y [--start --dur --track]` | render: g4 and g5 opened, re-saved; rectangles 600x150 at (0.1,0.1) measured 384..983 x 216..365 px in a 3840x2160 frame; (0.6,0.1) and (0.6,0.5) at 2304 / 1080 px; fill and white stroke colours exact; sh7 blue fill + yellow stroke | g4.prproj, g4_f0..3.png, g5_f0.png, sh7_f0.png |
| add_caption_graphics (burn captions as graphics) | MCP places one graphic per caption; same objects as add_title, one per cue | N text graphics | `caption-clips IN OUT --srt F.srt [--size S --color C --track N]` | render (x3: three cues, correct text and timing) | x3.prproj, x3_f0..2.png |
| create_caption_track (native captions from .srt) | import_media of caps.srt, then create_caption_track; before/after compare | see Captions table | `caption-track IN OUT --srt F.srt [--media-path WINPATH]` | survives save (x4 opened by Premiere, re-saved, 3 captions, texts and times intact); no readback tool exists for captions | cap1.prproj, x4.prproj, x4_saved.prproj |
| caption text / timing / style | cue text = Block FormattedTextData FlatBuffer; times = Caption TimeStart/End (exact) and track item Start/End (frame floored); style = `CaptionDataTemplateStyle` blob | | text and timing via `caption-track`; style blob not modified | text, timing: survives save; style: unverified | x4_saved.prproj |
| retime_caption_file | MCP tool edits a local SRT/VTT, never the project | nothing in the .prproj | `retime-srt IN.srt OUT.srt --shift SEC` (local file; to apply it to a project, re-run `caption-track` on a project without the track) | changes nothing in a project | caps_shift.srt |
| import_mogrt | import of the stock "Basic Title.mogrt" (mg2) vs add_title (t_alpha) | the same 34-object graphic plus `MogrtIdentifier` = the template capsuleID; no .mogrt path is stored; the template's JSON text blob is converted to a FlatBuffer by Premiere on import | `title` clones the same objects (text blob in JSON); an arbitrary .mogrt is NOT imported by the tool | unverified for .mogrt files other than stock Premiere-authored ones | mg2.prproj |
| mogrt editable parameters (After Effects templates, `clientControls`) | not captured: no After Effects-authored .mogrt on the machine was imported | would be a MGT parameter component (`get_mogrt_component`) | none | not possible here (not captured) | |
| create_mogrt_recipe / batch / library tools | write .mogrt files or library entries outside the project | nothing in the .prproj | none | changes nothing | |
| list_stock_titles | reads local .mogrt files | nothing | none | changes nothing | stock.json |
| set_graphics_white_luminance | get (203) then set 300, save, compare | `graphicsWhiteLuminance` in ProjectSettings ColorManagementSettings | `white-luminance IN OUT --nits N` | readback (wl450.prproj opened: `get_graphics_white_luminance` = 450) | wl300.prproj, wl450.prproj |

### Not done

- Shape text-free graphic only: the shape component sits in a graphic that keeps the Classic Lower Third identity (MogrtIdentifier rewritten to the plain title identifier by the tool; Premiere accepted it). Corner radius, other shapes: not done.
- Style of FlatBuffer text blobs (size, colour, font) by field: only text is writable in that format; the JSON format covers styling.
- Caption styling (`CaptionDataTemplateStyle`), per-caption position, caption formats other than subtitle (608/708/teletext/EBU), a second
  caption track, caption `Metadata` language.
- Reading a caption track back: no MCP tool can (`read_sequence_captions`: captionReadSupported false). Only "survives save" is established.
- After Effects-authored .mogrt (exposed controls): not captured; Premiere-authored stock mogrt: same objects as `title`.
- Shapes other than rectangles (ellipse, polygon, bezier tangents), gradient or multiple fills.
- Graphic keyframes (animated text/position), Essential Graphics layers with several text runs of different styles.
- Fallback if text could not be written (not needed here): render the graphic elsewhere with alpha (tests/media/overlay_alpha_360.png) and place it as a clip.

## Markers, colour labels, metadata

Source: `areas/c8_markers_metadata.md`. Tool: `tools/c8_markers_metadata.py`.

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
| marker on a timeline clip | add_marker with the REAL node id (from get_clip_at_position; k2) | none: the server answers "Timeline clips have no marker collection on this Premiere host; clip markers belong to the source project item and appear on every use of that media"; in the file the per-use clip shares the source's Markers object | use `add-marker --item NAME` (project item markers appear on every use) | settled: there is no separate timeline-clip marker store; a marker on a timeline clip IS a source-item marker (readback of the latter: F3). The refused call returned outcome unknown and set HOST_RECOVERY_REQUIRED | k2.log, F3 |
| colour label, project item | set_color_label x16 on 16 imported stills (L0 -> L1) | Column.PropertyText.Label on ClipProjectItem + asl.clip.label.name on its clips | `color-label IN OUT --item NAME --index 0..15` | readback: G1 (clipB index 9 by file) -> get_color_label 9; clipA 1 and SeqM 5 unchanged | L0, L1, G1, s13.log |
| colour label, timeline clip | `select_clips_by_color` (reads the label of timeline clips) on LB1 / LB2 (written by file), node ids from get_selected_clips | a timeline clip takes its label from the SOURCE project item (`Column.PropertyText.Label` / the item's clips). The per-use clip's own `asl.clip.label.name` is ignored | `color-label IN OUT --item NAME --index I` (changes every timeline use); `clip-label` writes the per-use copy only (no effect on Premiere) | readback: LB2 (clipA item label 9): select_clips_by_color 9 selects both clipA clips, 1 selects none; LB1 (per-use name 9, item still 1): 9 selects none, 1 selects both. get_color_label/set_color_label with a timeline node id: Item not found | LB1, LB2, k3.log, k4.log |
| metadata: Log Note (set_metadata, packet project, field `Column.Intrinsic.LogNote`) | M0 -> set_metadata -> save (MD0 -> MD1) | `<LogNote>text</LogNote>` in the `ClipLoggingInfo` of the item's MasterClip, right after `<ClipName>` (order: ClipName, LogNote, TimecodeFormat, MediaInPoint...); MasterClipChangeVersion +1 | `log-note IN OUT --item NAME --text T` | readback: `get_metadata` on MD1 (Premiere-written) and on LN1 (written by file, same bytes as MD1 for this element) both return `Column.Intrinsic.LogNote = lognote text` | MD0, MD1, LN1 |
| metadata: Scene, Shot, Comment, Description (set_metadata `Column.Intrinsic.Scene` ...) | the server answered "Premiere did not return the requested field value after the write" (Scene alone, and Scene after LogNote), outcome unknown, which sets HOST_RECOVERY_REQUIRED for everyone | unknown | none | not possible through the MCP (the write is refused or unreadable; do not retry, each try locks the host) | m1.log, m3.log |
| metadata: XMP packet (set_metadata packet xmp, set_xmp_metadata) | not run: Premiere writes it INTO the media file | none in the .prproj | none | not run on purpose | - |
| metadata: project metadata schema (add_custom_metadata_field, set_project_panel_metadata) | not run | the schema string `Project.Metadata.Schema` in the Project node properties (XML `xmp_definitions` with one `premierePrivateProjectMetaData` schema, empty in M0) | none | not captured | - |

### Not done

- Metadata: only Log Note is captured and writable. Other project-panel fields (Scene, Shot, Comment, Description) cannot be captured: set_metadata refuses them with an unknown outcome and locks the host. Their ClipLoggingInfo element names are unknown (only ClipName, LogNote, CaptureMode, TimecodeFormat, MediaInPoint/OutPoint, MediaFrameRate seen in about 1150 clips of other projects). Custom field schema (`Project.Metadata.Schema`) and XMP: not captured.
- Colour label by file: `color-label` written (G1) and diffs the same as Premiere's own change (only the two name fields), and readback matched. Readback done (s13: index 9). The 16 `asl.clip.label.color` numbers are unknown; Premiere's own set leaves them stale, so the tool does too.
- Timeline clip markers and labels: settled, see the function table (they are the source item's).
- Marker type FlashCuePoint, WebLink URL/frame target, arbitrary colour numbers, unsnapped times: not tested.
- Premiere's own update_marker / delete_marker not captured (update and delete are proven by readback of file edits only).

## Export, presets, Media Encoder

Source: `areas/c6_export.md`. Tool: `tools/c6_export.py`.

| function | how captured | what it writes | tool command | status | proof |
|---|---|---|---|---|---|
| export_sequence | server call | output file; the project is unchanged | `c6_export.py render` | render | out/*.mp4 (ffprobe_summary.txt) |
| export_and_verify | called 26 Nov; refused by a recovery flag set by another call | output + ffprobe check by the server. Server-side ffprobe is missing on Windows (export_sequence reports durationVerified false) | none | see Not done | s7.jsonl, s8.jsonl |
| export_frame | server call, 2.5 s | one PNG, 1280x720, straight alpha (hasAlpha true) | server only | render | fn/frame.png deleted, ffprobe: png 1280x720 |
| add_to_render_queue, start_batch_encode, encode_file, encode_project_item, export_sequence_job_start, get_export_job_status | not called: they hand off to the AME queue, and the AME route used here is the script (`c6_export.py ame`) | AME queue entries (AME keeps them in its own state, not in the .prproj) | none | not tested | |
| export_sequence_edl | server call, video track 0, 25 fps | CMX 3600 text, `FROM CLIP NAME` comments: 2 events (00:00:00:00-05:00, 05:00-15:00) matching the 2 clips | server only | readback of text | fn/v1.edl |
| export_as_fcp_xml | server call | xmeml version 4 file (19 KB), no translation dialog for this sequence | server only | file written, not re-imported | fn/seq.xml |
| export_omf | server call, 48 kHz 16 bit encapsulated | OMF file 2.9 MB + `seq.omfLog.txt` | server only | file written, not opened | (deleted, 2.9 MB) |
| export_aaf | server call | nothing: CEP backend has no Sequence.exportAsAAF; needs the UXP bridge (`export_aaf_uxp`), not available here | none | not possible (this host) | s7.jsonl |
| export_as_project | server call | a gzip .prproj (12.7 KB) holding only the active sequence (project export) | server only | gzip valid; not opened | fn/seq_only.prproj |
| export_sequence_review_frames, export_sequence_clip_review_frames, export_sequence_marker_review_frames | review frames call failed ("Premiere did not write any review frames") and left the recovery flag; clip/marker variants then not run | N frames as PNG in a folder | none | not possible (failed on this host; not retried per the rules) | s7.jsonl |
| export_review_markers | not called (writes CSV/JSON from caller-supplied rows; no Premiere state) | CSV or JSON file | none | changes nothing in Premiere | |
| export_facility_metadata_table | not called (writes an ALE table from supplied rows) | ALE text file | none | changes nothing in Premiere | |
| delete_preview_files | not called (deletes render cache files) | none in the .prproj | none | not tested | |
| enqueue_after_effects_render | forbidden by the brief | | | not tested | |

### Not done

- export_and_verify: refused while a recovery flag was set (retried once after the lead's reset, result in s8.jsonl if present); the server's ffprobe is missing on Windows, so its verification half probably cannot work here: unverified.
- HEVC preset, ADBEVideoBitrateEncoding names, frame-rate override (try changing the sequence rate), PNG/TIFF bit depth and alpha, DNxHR other levels (ADBEVideoResolution), H.264 profile/level, the checksum function of ParamArbData, loudness cross-check.
- OMF, FCP XML and the project export were not opened or imported back. AAF needs the UXP bridge.
- AME queue functions (add_to_render_queue and others) not called.
- Windows: the scheduled task `adobe_decode_ame` still exists (registered once, re-registered with -Force per run); delete it when the job is finished: `Unregister-ScheduledTask adobe_decode_ame -Confirm:$false`.

## Functions of the list that no area table names

- Project panel: import, bins, interpretation, proxies: none
- Sequences and tracks: `clear_sequence_in_out`, `set_sequence_display_format`, `set_sequence_field_type`, `set_sequence_frame_rate`, `set_sequence_in_out_points`, `set_sequence_pixel_aspect_ratio`, `set_sequence_resolution`, `set_sequence_settings`, `set_zero_point`
- Cut editing: clips on the timeline: `add_to_timeline_batch`, `batch_enable_disable`, `batch_rename_clips`, `insert_from_source`, `map_source_ranges_to_timeline`, `overwrite_clip`, `overwrite_from_source`, `remove_selected_clips`, `replace_clip_media`, `reverse_clip`, `ripple_remove_timeline_ranges`, `roll_edit`, `set_clip_properties_batch`, `set_clip_speed_qe`, `set_clip_start_time`, `slide_edit`, `slip_edit`, `speed_change`
- Video effects, keyframes, transitions: `batch_apply_effect`, `set_color_value`, `set_effect_property`
- Audio: effects from a template, transitions, mute, ducking: `set_clip_volume`, `set_clips_volume`
- Graphics, titles, captions: `create_mogrt_batch`, `import_mogrt_from_library`, `publish_mogrt_to_library`
- Markers, colour labels, metadata: `add_markers_batch`, `delete_marker`
- Export, presets, Media Encoder: none

Status of each: not done, unless an area row covers it under another name.

## Multicam

Not mapped. The server has no function that creates a multicam source sequence, so there was nothing to capture. It needs one Premiere-made project with a multicam sequence and a few angle switches to compare.

## Functions that are not project edits

These tools of the server do not change the project file, or only drive the interface (undo, selection, playback, analysis, planning, verification, opening and saving). They need no file operation:

`acknowledge_operation_recovery`, `analyze_loudness`, `analyze_video_interlacing`, `analyze_video_qc`, `apply_after_effects_render_handoff`, `apply_edit_plan`, `apply_extended_edit_plan`, `apply_mogrt_premiere_handoff`, `apply_scene_review_workflow`, `apply_send_clip_to_after_effects`, `apply_spot_workflow_plan`, `attach_custom_property`, `audit_project_structure`, `build_caption_artifact`, `build_edit_review_evidence`, `cancel_workflow_job`, `capture_frame`, `close_all_source_clips`, `close_project`, `close_sequence`, `close_source_monitor`, `compare_cmx3600_edls`, `create_project`, `create_project_backup`, `deselect_all_clips`, `detect_active_picture_bounds`, `detect_audio_transients`, `detect_beats`, `detect_motion_peaks`, `detect_scene_edits`, `detect_silence`, `detect_source_scene_changes`, `generate_media_contact_sheet`, `has_proxy`, `inspect_after_effects_render_templates`, `inspect_timeline_snapshot`, `invert_selection`, `is_work_area_enabled`, `manage_media_watch`, `manage_project_context`, `match_frame`, `move_playhead_to_edit`, `multiple_undo`, `navigate_playhead`, `normalize_loudness_file`, `open_extension`, `open_in_source`, `open_project`, `ping`, `plan_captions`, `plan_shot_match`, `play_source_monitor`, `play_timeline`, `prepare_transcript_workflow`, `preview_edit_plan`, `read_video_scopes`, `redo`, `save_project`, `save_project_as`, `save_workflow_checkpoint`, `select_all_clips`, `select_clips_by_color`, `select_clips_by_name`, `select_clips_by_pattern`, `select_clips_in_range`, `select_disabled_clips`, `select_item`, `set_active_sequence`, `set_clip_selection`, `set_playhead_position`, `set_workspace`, `start_local_analysis_job`, `stop_playback`, `transcribe_audio`, `undo`, `validate_cmx3600_edl`, `validate_export_preset`, `verify_after_effects_connection`, `verify_delivery_file`, `verify_fcpxml_media_references`
