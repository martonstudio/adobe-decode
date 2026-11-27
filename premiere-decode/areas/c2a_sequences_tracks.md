# c2a_sequences_tracks: sequences, tracks, nesting

Premiere 26.5.3 (Windows), captured 26 Nov 2026 with `ppro_mcp.py`, compared with `prproj_compare.py`. Tool: `tools/c2a_sequences_tracks.py` (templates for audio tracks in `tools/c2a_sequences_tracks_templates.json`). Tests: `tests/c2a_sequences_tracks/` (b*, c*, e*, g*, h*, t1_* are Premiere-made captures; F1..F5 `*_script.prproj` are tool-made files that were opened in Premiere; `runspec.py` is the capture runner).

Status words: `readback` = Premiere opened a file written by the tool and a read tool reported the value. `reproduced` = the tool's output compared with the Premiere-made twin shows no difference (prproj_compare, view state ignored) but was not opened. `unverified` = written, not opened.

## Objects and fields
Sequence objects are `Sequence` (ObjectUID = the sequence id the MCP reports), TrackGroups Video `228cda18-3625-4d2d-951e-348879e4ed93`, Audio `80b8e3d5-6dca-4195-aefb-cb5f407ab009`, Data `d8143ffe-eec4-4d2a-a909-d5f7bf094dc5`.

| where | field | meaning, units | written by |
|---|---|---|---|
| Sequence/Node/Properties | `MZ.InPoint`, `MZ.OutPoint` | sequence in / out, ticks (254016000000/s). Absent = not set | set_sequence_in_out_points; clear removes both |
| Sequence/Node/Properties | `MZ.WorkInPoint`, `MZ.WorkOutPoint` | work area, ticks, snapped to the frame grid (0.5 s at 25 fps -> 0.52 s = 132088320000). New sequence: In 0, Out = 60 s. The tool call reported failure ("bar off") but the points were written | set_work_area |
| Sequence/Node/Properties | `MZ.ZeroPoint` | start timecode, ticks (3600 s = 914457600000000). Absent = 0. MCP list_sequences shows it as `inPoint` | set_zero_point |
| Sequence/Node/Properties | `MZ.Sequence.VideoTimeDisplayFormat` | 100=24 TC, 101=25 TC, 102=29.97 DF, 103=29.97 NDF, 104=30 TC, 105=50, 106=59.94 DF, 107=59.94 NDF, 108=60, 109=Frames, 110=23.976 ... (code list of set_sequence_display_format). Default follows the frame rate | set_sequence_display_format |
| Sequence/Node/Properties | `MZ.Sequence.AudioTimeDisplayFormat` | 200 = samples, 201 = milliseconds | same |
| Sequence/Node/Properties | `MZ.Sequence.PreviewFrameSizeWidth/Height` | preview frame size; NOT changed by a frame size change | none |
| Sequence/Node/Properties | `HSL.TimelinePatchingAndTargeting.VideoPatches*`, `AudioPatches*` | source patch list JSON `[{"mNumber":0,"mState":2},...]`; written by Premiere on the first save after a patch change; a duplicate does not carry them | Premiere only |
| Sequence | `Name` | sequence name (also ClipProjectItem/ProjectItem/Name, MasterClip/Name, ClipLoggingInfo/ClipName) | rename |
| VideoTrackGroup/TrackGroup | `FrameRate` | ticks per frame = 254016000000/fps (25 fps 10160640000, 30 fps 8467200000) | set_sequence_frame_rate |
| VideoTrackGroup | `FrameRect` | `0,0,W,H`, sequence frame size. VideoClipTrackItem/FrameRect that equalled it changed with it | set_sequence_resolution |
| VideoTrackGroup | `FieldType` | element absent = progressive; 1 = upper field first (2 = lower, unverified); placed after FrameRect | set_sequence_field_type |
| AudioTrackGroup/TrackGroup | `FrameRate` | ticks per sample = 254016000000/rate (48000 -> 5292000, 44100 -> 5760000) | set_sequence_audio_settings |
| AudioClipTrack/AudioTrack, AudioComponentChain, AudioFader, AudioMeter | `FrameRate` | same ticks per sample. For 48000 the track and chain carry none; for any other rate every track, its chain and its fader/meter carry it (master track and panners keep 5292000) | same |
| VideoClipTrack / AudioClipTrack / ClipTrack/Track | `Index` (3 places: Track, ClipItems, TransitionItems), `ID`, `IsLocked` | position 0-based within the kind; ID unique per group, `NextTrackID` = last + 1 (video from 1, audio from 2, master audio 1); `IsLocked` true only when locked, element sits after `ID` | add / delete / lock |
| VideoClipTrack | `IsMuted` | true = eye off (track visibility); absent = visible | toggle_track_visibility |
| Track/Node/Properties | `MZ.TrackName` | custom name; absent = "Video N" / "Audio N" | rename_track |
| Track/Node/Properties | `MZ.TrackTargeted` | 1 / 0 record targeting; Premiere writes it when targeting is changed | set_target_track |
| Track/Node/Properties | `MZ.SourceTrackState` (2 = patched), `MZ.SourceTrackNumber` (-1 = none) | source patch state, written by Premiere on save | Premiere only |
| AudioClipTrack/AudioTrack | `ComponentOwner/Components` -> AudioComponentChain (AudioFader params Index 0 `Volume`, Index 1 `Mute`; AudioMeter), `Panner` -> panner object, `ID` GUID, `ChannelType` (absent stereo, 0 mono, 2 5.1), `NextPannerID` | audio track | add_tracks |
| AudioFader param `Mute` | `StartKeyframe` `-91445760000000000,true,0,0,0,0,0,0` + `CurrentValue` true = muted; absent = unmuted | mute_track |
| Panner classes | stereo `StereoToStereoPanProcessor` 7bf86a01-efbe-11d5-abc4-c1ce2b1e9090 (param `Balance` 0.5), mono `MonoToStereoPanProcessor` 33a94283-ee2c-11d5-abc4-c1cd7f9e3c10 (param `Pan` 0.5, layout `[{"channellabel":0}]`), 5.1 `S51ToStereoPanProcessor` 52454004-efca-11d5-abc4-c1cf8f1e2ca0 | |
| AudioTrackInlet/Sources | `Source Index=n ObjectURef=track` for every audio track | |
| master clip Video/AudioClip | `InPoint`, `OutPoint` (after `Source`, before `ClipID`) | project item source in / out, ticks | set_item_in_out |
| nested sequence on a timeline | an ordinary Video/AudioClipTrackItem whose SubClip -> MasterClip is the sequence's MasterClip; its per-use clip `Source` = the sequence's Video/AudioSequenceSource; Link object groups video + audio item; the sequence's SequenceSource `OriginalDuration` changes from 0 to the length once used | place a sequence item |

Sequence project chain (one sequence = 62 objects when empty): ClipProjectItem -> MasterClip -> AudioClip + VideoClip (+ ClipLoggingInfo, AudioComponentChain, ClipChannelGroupVectorSerializer / ClipChannelVectorSerializer / ClipChannelSerializer) -> AudioSequenceSource (+2 SecondaryContent) + VideoSequenceSource -> Sequence -> Video/Audio/DataTrackGroup -> tracks (+ AudioMixTrack, AudioTrackInlet, VideoComponentChain, DefaultPanProcessor, Link). The ClipProjectItem is listed in the bin's `ProjectItemContainer/Items` (new `Item Index=n`).

## Functions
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

## Rules and traps
- Premiere 26.5.3 opened every file written by this tool (F4: three sequences, two cloned by file, tracks added and deleted by file; F5: sequence created in an empty project by file). The old "damaged project" refusal (four sequences written wholly by script, Premiere 2027, 21 Nov) was NOT reproduced; this area could not test Premiere 2027, so the cause stays unknown. What was done differently: clones of Premiere-made objects only, new ObjectIDs above the max, `check_refs` clean, text edits that leave every other byte as it is, gzip with mtime 0.
- Duplicate: nothing outside the sequence's own tree may be cloned. Stop at the source media (`*MediaSource`, `Media`) and at other MasterClips; the clone's per-use clips keep pointing at the shared media. A clone that kept `HSL.TimelinePatchingAndTargeting.*` or `MZ.SourceTrack*` differs from what Premiere writes (Premiere drops them in the copy).
- GUID text elements to regenerate in a clone: `ClipID`, and `ID` when its text is a GUID (track, item, group). `MediaType` and ClassIDs are type constants: never regenerate.
- New ClipProjectItem of a duplicate gets `Node/ID` = Project `NextID` and NextID +1; a Premiere-created new sequence does not (NextID unchanged).
- Premiere renumbers `Index` of all later tracks on delete and keeps the track `ID`s.
- Panner ids (`NextPannerID`, panner Component ID 4294967280...) are a per-sequence block: a duplicate takes the next lower block (42949672 79/78). The tool reproduces that; no effect on opening seen.
- Premiere regenerates `PreviewFormatIdentifier` of the sequence on save; an unmatched value was accepted.
- Shared Premiere: a timed-out or failed MCP call sets "recovery required" for ALL callers (`HOST_RECOVERY_REQUIRED`). Fix inside one session: `inspect_operation_recovery {backend: cep}` then `acknowledge_operation_recovery` with the returned revisions and `reviewed: true` (stale revisions are refused: do both calls in one server process, as `runspec.py` does).
- `set_work_area` reports failure when the bar is off but writes the points; `set_sequence_pixel_aspect_ratio` and `set_track_states` solo are refused by the host.

## Not done
- Pixel aspect ratio of a sequence (field not found: needs a DV preset sequence from create_sequence_from_preset and a compare).
- Audio channel type of a sequence (mono / 5.1 master), work area bar enabled flag, lower field order value.
- Nest / unnest / subsequence of a range: needs clips; belongs with c2b.
- create_sequence_from_clips with new clips (c2b/c1).
- Premiere 2027 behaviour (this run used 26.5.3).

## Sequence audio settings and Bars and Tone (a4)
Tool: `tools/c2a_sequences_tracks_audio.py` (template data in `c2a_sequences_tracks_audio_templates.json`). Tests: `tests/c2a_sequences_tracks/a4_*` (a4_base = Premiere-made, one stereo clip on A1, 4 audio tracks; a4_tw51 / twmc / twmono / tw44 / twbars = Premiere-made twins; a4_my* = tool-made). Windows folder `C:\adobe_decode\a4\`.

| Function | What it writes | Command | Status | Proof |
|---|---|---|---|---|
| channel type stereo -> 5.1 / multichannel / mono (also back to stereo) | master AudioMixTrack `<ChannelType>` (2 / 3 / 0; stereo = absent); every audio track: Panner object replaced in place (5.1 StereoTo51PanProcessor with 4 params Left-Right, Front-Rear, Center %, LFE dB, output labels 100..105; multichannel StereoTo16ChannelPanProcessor v2 with DirectPanProcessor + Matrix `[[0,[0]],[1,[1]]]`, 32 output labels 0; mono StereoToMonoPanProcessor, no params, param objects deleted), new track ObjectUID, new numeric track `ID` from `NextTrackID`, `NextTrackID` += track count, new AudioTrack GUID, `CM.KeyframeMode` removed; mono also: sequence master AudioClip layout `[{"channellabel":0}]`, second SecondaryContentItem and its SecondaryContent deleted | `channel-type IN OUT --seq N --type mono|stereo|5.1|multichannel` | opened (Premiere opened 5.1 and multichannel and mono files, sequence active, tracks listed). Value readback not possible (see traps). File-level: prproj_compare against the Premiere-made twin shows the same object counts and only IDs/GUIDs, ClipID, ESP.* clip tags, MasterClipChangeVersion, and (my files keep) track `MZ.TrackTargeted` that Premiere dropped | a4_tw51/a4_my51, a4_twmc/a4_mymc, a4_twmono/a4_mymono.2 |
| channel type back to stereo | same objects restored (panner with 1 Balance param, ChannelType removed, mono master clip two channels) | same, `--type stereo` | unverified in Premiere; prproj_compare of back-converted file against a4_base: same objects, only NextTrackID/IDs differ | a4_back_* |
| sequence sample rate | AudioTrackGroup FrameRate and the per-track / chain / fader / meter FrameRate (c2a `set-audio-rate`, called by this tool) | `sample-rate IN OUT --seq N --hz 44100` | readback: sampleRateHz 44100 after reopening my file, same as the Premiere-made twin a4_tw44 | a4_tw44n, a4_my44n |
| create_bars_and_tone | 17 objects cloned from a Premiere-made capture (ClipProjectItem "Bars and Tone", MasterClip, VideoClip, AudioClip, Video/AudioMediaSource, Media with FilePath `1111577171`, streams, chain, logging, channel serializers) with new ObjectIDs / UIDs / ClipIDs; item `<ID>` from Project NextID (then +1); entry in the root bin Items; `--seconds S` sets the clip OutPoints to a whole number of 29.97 frames | `bars-tone IN OUT [--seconds S]` | readback: list_project_items shows "Bars and Tone", get_project_item_info frameRate 29.97, outPoint 4.9716 (default) and 3.003 (`--seconds 3`) | a4_twbars, a4_mybars, a4_mybars3 |

Traps and limits (a4):
- `inspect_sequence_av_settings.channelType` reports 1 after reopening a saved file even for the Premiere-made twins (5.1, multichannel, mono): it shows the live value only after `set_sequence_audio_settings` in the same session. So the channel type cannot be read back from a reopened file with this server; the proof is the open + the twin comparison. Sample rate does read back after reopen.
- Several open projects share the sequence id (copies of one base): use unique sequence names (`rename-seq`) before `set_active_sequence`, otherwise the name may resolve in another open project.
- Bars and Tone: width, height and timebase of the capture are the server default (29.97, pixel aspect 1.2121); other sizes are not scripted (the Media ImporterPrefs / ModificationState are binary blobs copied verbatim from Premiere, `FilePath` is a Premiere-internal number, not reproduced for other settings). Adding two Bars and Tone items gives both the same FilePath: unverified.
- Not copied: Premiere's `ESP.*` (Essential Sound "sfx" tag) properties on the clip item after a channel-type change; the file opens without them (unverified whether the panel differs).
