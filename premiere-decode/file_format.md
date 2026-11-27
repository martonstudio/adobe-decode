# The .prproj file format, by area

Built by `tools/build_docs.py` from the area files; do not edit by hand.
What each object class and field means, which action writes it, and what made Premiere refuse or ignore a file. From Premiere Pro 26.5.3 on Windows 10 unless a section says otherwise. The envelope (gzip XML, object ids and references, ticks) and the audio effect blobs are in `../premiere.md` and `AGENTS.md`. Which function has a working file operation: `coverage.md`.

# Project panel: import, bins, interpretation, proxies

Source: `areas/c1_ingest.md`.

Premiere 26.5.3 on Windows 10, 26 Nov 2026. Status words: `readback` = Premiere opened the file written by `tools/c1_ingest.py` and reported the value through the MCP; `unverified` = written, not opened; `not possible` = see the row. Files: `tests/c1_ingest/` (step files `s*.json`, logs `s*.log.jsonl`, projects). Tool: `tools/c1_ingest.py` (Python 3 stdlib, text edit, never touches IN, refuses an existing OUT, refuses to write with a dangling reference).

## Objects and fields

### Import chain of one imported file (Premiere-made; what the tool clones)
- `ClipProjectItem` (ObjectUID, ClassID cb4e0ed7-aca1-4171-8525-e3658dec06dd): `ProjectItem/Name`, `ProjectItem/Node/ID` (value taken from `Project/NextID`, which is then +1; root bin = 1000000, first item 1000001), `ProjectItem/Node/Properties`: `project.icon.view.grid.order` (position in its bin; absent for the first item of a nested bin), `Column.PropertyText.Label` (label colour name, not on subclips); `MasterClip ObjectURef`. Listed in its bin by `ProjectItemContainer/Items/Item Index=n ObjectURef`.
- Displayed name: the panel shows `MasterClip/Name`. `ProjectItem/Name` keeps the name from creation: a rename changes only `MasterClip/Name` and `ClipLoggingInfo/ClipName` (verified in Premiere's own file). Tools that look an item up by name must match `MasterClip/Name`.
- `MasterClip` (fb11c33a-..., v12): `LoggingInfo`, `AudioComponentChains` (one `AudioComponentChain` per audio clip), `Clips` (index 0 = VideoClip when the file has video, then audio clips), `AudioClipChannelGroups`, `Name`, `DefMappingID` (the same GUID in every import), `MasterClipChangeVersion` (Premiere raises it on every save that touches the item; irrelevant to a writer).
- `ClipLoggingInfo` (77ab7fdd-..., v10): `ClipName`, `TimecodeFormat` (101 file with video, 200 audio only), `MediaInPoint` 0, `MediaOutPoint` ticks, `MediaFrameRate` (ticks per frame; audio only 5292000 = ticks per sample at 48 kHz), `CaptureMode` 1 (audio only).
- `VideoClip` / `AudioClip` (per master): `Clip/Node/Properties/asl.clip.label.color|name` (video 6769408 `BE.Prefs.LabelColors.1`, audio only 480554 `...2`), `MarkerOwner/Markers`, `Source`, `ClipID` (GUID, unique per object), `InUse false`; stills also `InPoint 0`, `OutPoint 1262874412800` (4.97 s default still length). Stereo file: ONE AudioClip with two `SecondaryContent` (ChannelIndex 0, 1). Mono: one AudioClip, layout `[{"channellabel":0}]`. 4 channel recorder WAV: 4 mono AudioClips, 4 `AudioMediaSource`, 4 `Media` (same FileKey and states, `StreamNumber` 1..3 on channels 1..3, `CCFileModTime` on channel 0 only), 4 `AudioStream` (peak file names `... 48000.pek`, `48000_1.pek`, ...).
- `VideoMediaSource` / `AudioMediaSource`: `MediaSource/Content` (empty for a whole file), `MediaSource/Media ObjectURef`, `OriginalDuration` ticks (still 10973491200000000).
- `Media` (7a5c103e-..., v30): `AudioStream` / `VideoStream` refs, `ModificationState` (base64 of the UTF-16LE text of the 36 character state string, BinaryHash = random `8-4-4-4-4` hex + `00000054`), `RelativePath`, `FilePath`, `ImplementationID` (1fa18bfa-..., same for all), `Title`, `FileKey`, `ConformedAudioRate` 5292000 (files with audio), `ContentAndMetadataState` (`8-4-4-4-4` hex + `00000024`), `ActualMediaFilePath`, `CCFileModTime` (file mtime in microseconds), `Infinite true` (stills), `StreamNumber`, `AlternateStart` + `UseAlternateStart` (start time, below), `IsProxy true` (proxy media).
- `AudioStream` (0b5cf52f-..., v8): `FrameRate` 5292000, `AudioChannelLayout`, `Duration`, `SampleType` (3 wav pcm16, 7 aac), `ConformedAudioPath`, `PeakFilePath` (cache under `C:\Users\<user>\AppData\Roaming\Adobe\Common\Peak Files\<date>\`).
- `VideoStream` (a36e4719-..., v23), element order matters to nothing we saw but the tool keeps Premiere's: `FrameRate` (ticks per frame), `Duration`, `OverriddenFieldType`, `OverriddenPAR`, `IgnoreAlpha`, `FrameRect` (`0,0,W,H`), `CodecType` (FourCC as int; avc1 1635148593, ProRes Proxy apco 1634755439, png 1886283552), `IsFrameRateOverridden`, `OveriddenFrameRate` (sic: Premiere's spelling), `OriginalColorSpace` (JSON), `IsPAROverridden`, `AlphaType`, `IsIgnoreAlphaOverridden`, `OverriddenIgnoreAlpha`, `IsFieldTypeOverridden`, `FieldTypeIsUncertain`, `OriginalImageOrientationType`, `IsStill true` (still), `IsNumberedStills true` (image sequence).
- Image kinds: a still has `FrameRate 8475667200` (29.97 fps), `Duration` placeholder, `IsStill`; an image sequence imported with `import_image_sequence` is one item with `IsNumberedStills true`, `FrameRate 8475667200`, `Duration` = frames x 8475667200 (10 frames: 84756672000), `Media/FilePath` = the first file; PNG with alpha: `AlphaType 1`; mp4 clone: `AlphaType 3`, `IgnoreAlpha true`. `import_folder` imports the files of the folder flat into the target bin (no bin is created for the folder).
- Windows paths: `FilePath` and `ActualMediaFilePath` = `C:\adobe_decode\media\x.mp4` (drive letter, backslashes). `RelativePath` = relative to the folder of the .prproj, written with backslashes: `..\media\x.mp4`, `.\seq\frame_001.png`. Premiere's own save writes a second `RelativePath` element after `ContentAndMetadataState` (harmless duplicate). `Title` = file name. No `MediaFileHistory` on a fresh import. (macOS projects: `/Users/...`, forward slashes.)
- `FileKey`: Premiere keeps one key per file path in its own media database. A random FileKey in a written file is accepted; for a file Premiere already knows it replaces the key with the stored one (clipB: written `b9682512-...`, saved `0510d5b1-...` = the key an earlier import of the same path got). Do not use FileKey to identify a file across projects.

### Bins
- `BinProjectItem` (dbfd6653-24da-480e-a35e-ba45e9504e4b, v1): `ProjectItem/Node/ID` (NextID), `ProjectItem/Name`, `ProjectItemContainer/Items/Item Index ObjectURef` (children; no `Items` element while empty). Root bin: `RootProjectItem`. A bin at the root has `Properties/project.icon.view.grid.order` = its index and `list.view.expanded.state.<GUID>` (panel state, GUID with `_45_` for `-`; optional); a nested bin has no `Properties`.
- `SmartBinProjectItem` (16113554-3739-46b3-acd5-df0f05c78161, v2): wraps a `BinProjectItem` (its container lists the current MATCHES by ObjectURef, including subclips) + `QueryDefinition ObjectRef`. `QueryDefinition` (e9ea13f2-0f80-4593-8fa6-95e2d3deabb1, v3): `Operator 0`, `Operand` (text), `IsEnabled true`. Only `Operator 0` with text `wav` was captured (it matched file names containing wav, subclip included through its source name). Other operators/columns unverified.
- Subclip: a full second chain (`ClipProjectItem`, `MasterClip` with `Name` = subclip name, `ClipLoggingInfo` with `ClipName`, `MediaInPoint`, `MediaOutPoint`, own AudioClip/VideoClip with new `ClipID`, own `Video/AudioMediaSource` with `Content/StartBoundary`, `EndBoundary` (= in/out ticks), `BoundariesAreHard false`, own `Media` object (new ObjectUID, same FileKey and state hash as an empty reference, same paths)). `ProjectItem/Name` = display name of the source at that moment. In and out are stored as the requested time + 1/4 of a unit (unit = video frame, or audio sample 5292000 ticks): video 2 s -> 510572160000 (= 2 s + 2540160000), wav 1 s -> 254017323000 (= 1 s + 1323000). Premiere reports the item's in point as the requested value.

### Footage interpretation, start time, proxies, project settings
- Frame rate override (`set_override_frame_rate`, or `frame_rate` of `set_footage_interpretation`): on the VideoStream `IsFrameRateOverridden true`, `OveriddenFrameRate` = trunc(254016000000 / fps) ticks (30 -> 8467200000; 23.976 -> 10594594594). `set_footage_interpretation` also rewrites `OriginalDuration` of the VideoMediaSource and AudioMediaSource to frames x new ticks per frame (250 frames at 23.976: 2648648648500); `set_override_frame_rate` left both unchanged. Premiere reads the clip length back as frames / fps either way (23.976: 10.427 s, 30: 8.333 s).
- Pixel aspect (`set_override_pixel_aspect_ratio`): `OverriddenPAR` text `n,d` (`4,3`) + `IsPAROverridden true`. Readback 1.33333.
- Field order (`set_footage_interpretation field_type`): `IsFieldTypeOverridden true` + `OverriddenFieldType` n; 0 = progressive, 1 = upper first, 2 = lower first (tool's wording, readback gives the same numbers); -1 (no override) removes `IsFieldTypeOverridden`. The tool re-applies the whole interpretation on every call: calling it with only `field_type` wrote `OveriddenFrameRate` = native rate and `IsIgnoreAlphaOverridden true` + `OverriddenIgnoreAlpha true` too. A later call with only `frame_rate` cleared the field override. Combining overrides needs one call, or the file tool.
- Alpha: `get_footage_interpretation` shows `alphaUsage` (always 0 here), `ignoreAlpha`, `invertAlpha`. `IsIgnoreAlphaOverridden true` + `OverriddenIgnoreAlpha true|false` on the VideoStream sets `ignoreAlpha` (readback: png true, mp4 false). `AlphaType` (0, 2, 3, 4 written on a PNG) and `IgnoreAlpha` on the stream do not change any readback. The Premiere "alpha channel: straight / premultiplied / invert" settings: no tool sets them, so no capture (not possible here).
- Start time (`set_start_time`): `Media/AlternateStart` (ticks; 5 s = 1270080000000) after `FileKey`, `UseAlternateStart true` after `ConformedAudioRate` (audio only files: right after `AlternateStart`).
- Proxy (`manage_proxies attach`): `VideoMediaSource/MediaSource/Content/ProxyMedia ObjectURef` -> a new `Media` (clone of the original, `FilePath` = proxy, `RelativePath`, new FileKey and state, `IsProxy true`, own AudioStream and VideoStream; the proxy VideoStream has its own `FrameRect` plus `IsFrameRectOverridden true` + `OverriddenFrameRect` = original size); `AudioMediaSource/.../Content/AudioProxies/AudioProxyItem Index ObjectRef` -> one `AudioProxy` (56e9cdb3-7244-44ff-98a3-f1932ebf202d: `ProxyMedia ObjectURef`, `ProxyStreamIndex`, `OriginalSecondaryIndex`) per audio channel. Detach removes all of it (byte identical to the project before attaching).
- Offline: `Media/OfflineReason` 5 (value after `set_offline true`).
- `ScratchDiskSettings` (4c6ed82b-..., v4): `AudioPreviewLocation0`, `VideoPreviewLocation0`, `CapturedVideoLocation0`, `DVDEncodingLocation0`, `TransferMediaLocation0`, `CCLibrariesLocation0`, `AutoSaveLocation0`, `CapsuleMediaLocation0`: text `SameAsProject` or a folder path.
- `IngestSettings` (2db8f76b-..., v2): `Action` (`copy`), `Enabled` (`false`; `set_transcode_on_ingest true` writes `true` and a `MachineID` GUID).

## Rules and traps

- An imported item = the whole closure of references from the `ClipProjectItem`. Clone it as a unit, give every ObjectID a new number above the maximum and every ObjectUID a new GUID, replace refs (ObjectRef and ObjectURef), new `ClipID` per clip object.
- Do not use the `ProjectViewState` ids (1..54 nested inside `Project`): they collide with the top level ids and must stay untouched; the reference check has to leave the `Project` object out.
- `Project/NextID` is the Node/ID counter: take the value for the new item, store +1.
- Premiere does not need peak or conformed audio cache paths (they were left out, files opened and played); it writes them on save.
- No cache file, no `CCFileModTime`, a made-up FileKey, ModificationState and ContentAndMetadataState are accepted; a stream layout that disagrees with the file is rebuilt by Premiere on open.
- Item names in the panel come from `MasterClip/Name`; do not write a new name only into `ProjectItem/Name`.
- Opening a project that Premiere already has open (even in the background) can return "did not open ... as the active project"; open a copy under a new name. (j8_folder.prproj failed this way after Premiere had saved it in the same session.)
- `set_footage_interpretation` overwrites the whole interpretation on each call; check the readback fields after each call.
- `delete_project_item` through the MCP failed here after creating a temporary bin (HOST_RECOVERY_REQUIRED afterwards); do not use it on a shared Premiere.
- A shared Premiere can ask for `inspect_operation_recovery` + `acknowledge_operation_recovery {backend:"cep", reviewed:true, expected_recovery_revision, expected_host_state_revision}` before any other call (another agent's uncertain operation). `tests/c1_ingest/ack.sh` and `runq.sh` do it.
- Timeline items that use a project item must not be deleted by file: the tool refuses when an object outside the closure refers into it.

# Sequences and tracks

Source: `areas/c2a_sequences_tracks.md`.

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

## Rules and traps

- Premiere 26.5.3 opened every file written by this tool (F4: three sequences, two cloned by file, tracks added and deleted by file; F5: sequence created in an empty project by file). The old "damaged project" refusal (four sequences written wholly by script, Premiere 2027, 21 Nov) was NOT reproduced; this area could not test Premiere 2027, so the cause stays unknown. What was done differently: clones of Premiere-made objects only, new ObjectIDs above the max, `check_refs` clean, text edits that leave every other byte as it is, gzip with mtime 0.
- Duplicate: nothing outside the sequence's own tree may be cloned. Stop at the source media (`*MediaSource`, `Media`) and at other MasterClips; the clone's per-use clips keep pointing at the shared media. A clone that kept `HSL.TimelinePatchingAndTargeting.*` or `MZ.SourceTrack*` differs from what Premiere writes (Premiere drops them in the copy).
- GUID text elements to regenerate in a clone: `ClipID`, and `ID` when its text is a GUID (track, item, group). `MediaType` and ClassIDs are type constants: never regenerate.
- New ClipProjectItem of a duplicate gets `Node/ID` = Project `NextID` and NextID +1; a Premiere-created new sequence does not (NextID unchanged).
- Premiere renumbers `Index` of all later tracks on delete and keeps the track `ID`s.
- Panner ids (`NextPannerID`, panner Component ID 4294967280...) are a per-sequence block: a duplicate takes the next lower block (42949672 79/78). The tool reproduces that; no effect on opening seen.
- Premiere regenerates `PreviewFormatIdentifier` of the sequence on save; an unmatched value was accepted.
- Shared Premiere: a timed-out or failed MCP call sets "recovery required" for ALL callers (`HOST_RECOVERY_REQUIRED`). Fix inside one session: `inspect_operation_recovery {backend: cep}` then `acknowledge_operation_recovery` with the returned revisions and `reviewed: true` (stale revisions are refused: do both calls in one server process, as `runspec.py` does).
- `set_work_area` reports failure when the bar is off but writes the points; `set_sequence_pixel_aspect_ratio` and `set_track_states` solo are refused by the host (the pixel aspect ratio is written by file, see its row).

## Sequence audio settings and Bars and Tone (a4)

Tool: `tools/c2a_sequences_tracks_audio.py` (template data in `c2a_sequences_tracks_audio_templates.json`). Tests: `tests/c2a_sequences_tracks/a4_*` (a4_base = Premiere-made, one stereo clip on A1, 4 audio tracks; a4_tw51 / twmc / twmono / tw44 / twbars = Premiere-made twins; a4_my* = tool-made). Windows folder `C:\adobe_decode\a4\`.

| Function | What it writes | Command | Status | Proof |
|---|---|---|---|---|
| channel type stereo -> 5.1 / multichannel / mono (also back to stereo) | master AudioMixTrack `<ChannelType>` (2 / 3 / 0; stereo = absent); every audio track: Panner object replaced in place (5.1 StereoTo51PanProcessor with 4 params Left-Right, Front-Rear, Center %, LFE dB, output labels 100..105; multichannel StereoTo16ChannelPanProcessor v2 with DirectPanProcessor + Matrix `[[0,[0]],[1,[1]]]`, 32 output labels 0; mono StereoToMonoPanProcessor, no params, param objects deleted), new track ObjectUID, new numeric track `ID` from `NextTrackID`, `NextTrackID` += track count, new AudioTrack GUID, `CM.KeyframeMode` removed; mono also: sequence master AudioClip layout `[{"channellabel":0}]`, second SecondaryContentItem and its SecondaryContent deleted | `channel-type IN OUT --seq N --type mono\|stereo\|5.1\|multichannel` | readback: Premiere 26.5.3 opened the 5.1, multichannel and mono files made from a 26.x base, sequence active, tracks listed. The channel type value is not readable (see traps; render also tried: not possible). File-level: prproj_compare against the Premiere-made twin shows the same object counts and only IDs/GUIDs, ClipID, ESP.* clip tags, MasterClipChangeVersion, and (my files keep) track `MZ.TrackTargeted` that Premiere dropped | a4_tw51/a4_my51, a4_twmc/a4_mymc, a4_twmono/a4_mymono.2 |
| channel type back to stereo | same objects restored (panner with 1 Balance param, ChannelType removed, mono master clip two channels) | same, `--type stereo` | readback: Premiere 26.5.3 opened the 5.1-to-stereo file (k7_ct_back), sequence active, 3 audio tracks, clips as in the base; channel type value not readable (see traps); prproj_compare of back-converted file against a4_base: same objects, only NextTrackID/IDs differ | a4_back_* |
| sequence sample rate | AudioTrackGroup FrameRate and the per-track / chain / fader / meter FrameRate (c2a `set-audio-rate`, called by this tool) | `sample-rate IN OUT --seq N --hz 44100` | readback: sampleRateHz 44100 after reopening my file, same as the Premiere-made twin a4_tw44 | a4_tw44n, a4_my44n |
| create_bars_and_tone | 17 objects cloned from a Premiere-made capture (ClipProjectItem "Bars and Tone", MasterClip, VideoClip, AudioClip, Video/AudioMediaSource, Media with FilePath `1111577171`, streams, chain, logging, channel serializers) with new ObjectIDs / UIDs / ClipIDs; item `<ID>` from Project NextID (then +1); entry in the root bin Items; `--seconds S` sets the clip OutPoints to a whole number of 29.97 frames | `bars-tone IN OUT [--seconds S]` | readback: list_project_items shows "Bars and Tone", get_project_item_info frameRate 29.97, outPoint 4.9716 (default) and 3.003 (`--seconds 3`) | a4_twbars, a4_mybars, a4_mybars3 |

Traps and limits (a4):
- `inspect_sequence_av_settings.channelType` reports 1 after reopening a saved file even for the Premiere-made twins (5.1, multichannel, mono): it shows the live value only after `set_sequence_audio_settings` in the same session. So the channel type cannot be read back from a reopened file with this server; the proof is the open + the twin comparison. Sample rate does read back after reopen.
- Several open projects share the sequence id (copies of one base): use unique sequence names (`rename-seq`) before `set_active_sequence`, otherwise the name may resolve in another open project.
- Bars and Tone: width, height and timebase of the capture are the server default (29.97, pixel aspect 1.2121); other sizes are not scripted (the Media ImporterPrefs / ModificationState are binary blobs copied verbatim from Premiere, `FilePath` is a Premiere-internal number, not reproduced for other settings). Adding two Bars and Tone items gives both the same FilePath: unverified.
- Not copied: Premiere's `ESP.*` (Essential Sound "sfx" tag) properties on the clip item after a channel-type change; the file opens without them (unverified whether the panel differs).

# Cut editing: clips on the timeline

Source: `areas/c2b_cut_editing.md`.

Premiere 26.5.3 (Windows), server premiere-pro-mcp 1.31.0. Tool: `tools/c2b_cut_editing.py` (+ `c2b_cut_editing_ops.py`, `c2b_cut_editing_more.py`). Tests: `tests/c2b_cut_editing/` (B* = Premiere-made bases, M*/S*/L*/D* = Premiere-made after-states, P*/Q*/W* = written by the tool). Status words: readback / render / unverified / not possible. Written during the run; see Not done.

## Objects and fields

One placed clip with picture and sound = 11 objects (+ 2 SecondaryContent per stereo audio clip) and one Link:

| object (element) | ClassID | fields that matter |
|---|---|---|
| `VideoClipTrackItem` | 368b0406-29e3-4923-9fcd-094fbf9a1089 v8 | `ClipTrackItem/ComponentOwner/Components` -> VideoComponentChain; `ClipTrackItem/TrackItem/Node/ID` (int, = Project `NextID` at creation, then NextID+1; unique); `TrackItem/Start` (ticks, omitted when 0), `TrackItem/End` (ticks); `ClipTrackItem/SubClip`; `ClipTrackItem/IsMuted` true = clip disabled (absent = enabled; sits after SubClip); then `PixelAspectRatio`, `ToneMapSettings`, `FrameRect` (= sequence frame size). |
| `AudioClipTrackItem` | 064ec682-9ba6-11d5-af2d-9ca32c7d6164 v11 | same ClipTrackItem; extra `ID` (GUID, new per item), `PreRenderComponentChainHashVersion` 1. Premiere adds `Node/Properties` ESP.Tag=sfx (+PresetGuid, ClipMixTypeID, AdjustmentsModeID) to an audio item when it places it; harmless, the tool does not write it. |
| `SubClip` | e0c58dc9-dbdd-4166-aef7-5db7e3f22e84 v6 | `Clip` -> per-use clip; `MasterClip` ObjectURef -> the source MasterClip; `Name` = the clip's NAME ON THE TIMELINE (rename writes only this); `OrigChGrp` 0. |
| per-use `VideoClip` / `AudioClip` | 9308dbef-... v11 / b8830d03-... v8 | `Clip/Source` = the master clip's stream source (shared), `Clip/MarkerOwner/Markers` = master's Markers (shared), `OutPoint`, `InPoint` (source ticks; InPoint written even when 0), `ClipID` (new GUID per use), label properties; audio adds `SecondaryContents` (one `SecondaryContent` f9d004b5-... per channel, `Content` -> the audio source, `ChannelIndex`) and `AudioChannelLayout`. Timeline duration = End - Start = OutPoint - InPoint (speed 100 percent). |
| `VideoComponentChain` / `AudioComponentChain` | 0970e08a-... v3 / 3cb131d1-... v4 | default chains: video DefaultMotion/DefaultOpacity true (ids 1, 2); audio DefaultVol true, DefaultVolumeComponentID 1, DefaultChannelVolumeComponentID 2, AudioChannelLayout, ChannelType 1 (stereo). Mono audio chain written by the tool: UNVERIFIED. |
| `Link` | 149d4ea5-a7d4-4b34-9bb7-16d783904bf2 | `TrackItemGroup/TrackItems/TrackItem Index=n ObjectRef` (video first, audio second). Listed in `Sequence/PersistentGroupContainer/LinkContainer/Links/Link Index=n`. Link / unlink = create / delete this object and its list entry. |
| track (`VideoClipTrack`, `AudioClipTrack`) | f68dcd81-... / 097f6203-... | `ClipTrack/ClipItems/TrackItems/TrackItem Index=n ObjectRef` ordered by Start (the element is omitted while the track is empty). |
| `VideoSequenceSource`, `AudioSequenceSource` | | `OriginalDuration` = end of the last clip of the sequence (ticks); `MasterClip` of the sequence: `MasterClipChangeVersion` rises with every edit (tool bumps it by 1; value is not checked by Premiere as far as seen). |

Time: ticks 254016000000/s; sequence frame = VideoTrackGroup `FrameRate` ticks (25 fps = 10160640000).

## Rules and traps

- `move_clip` of a linked clip moves only the clip you name; `move_clip_to_track` drops the Link. The tool moves the family by default (`--no-linked` for Premiere's behaviour).
- `trim_clip` needs exactly one of new_in_seconds / new_out_seconds per call.
- `replace_clip` refuses an item with audio (it would overwrite the audio track); needs a video-only item.
- HOST_RECOVERY_REQUIRED from the server: another caller's uncertain operation blocks every call until someone inspects and acknowledges it (`inspect_operation_recovery`, `acknowledge_operation_recovery` with reviewed true). An agent may not acknowledge on its own; retry loop `tests/c2b_cut_editing/retry.sh`.
- Duplicate sequence GUID across open projects: a readback after `open_project` may report a project that shares the sequence GUID. Use clip times that differ from the base project.

# Video effects, keyframes, transitions

Source: `areas/c9_video_effects.md`.

Premiere 26.5.3 (Windows), driven through ppro_mcp.py; files in `tests/c9_video_effects/`. Tool: `tools/c9_video_effects.py` (ops below), inventory extractor `tools/c9_video_effects_inv.py`. Status words: readback = Premiere opened the file and reported the value; render = measured in an exported frame (`export_frame`, PNG with alpha, bounding box / alpha of the opaque pixels); unverified = written, not opened.

## Blocking assumption: result

Video effect parameters are PLAIN TEXT. No hashed blob decides the value. A parameter object has `<StartKeyframe>` (value when not time varying) and, when animated, `<IsTimeVarying>true</IsTimeVarying>` + `<Keyframes>`. Proven by render: Motion Scale 25 and Position 0.75:0.5 written by file (e_m2.prproj) -> exported frame bbox (1280,450)-(1600,630) = 320x180 centred on (1440,540) = 25 percent of 1280x720 at 0.75*1920, 0.5*1080. Crop L25 R25 T0 B50 and Opacity 50 by file (e_c2) -> bbox 640..1280 x 180..540, alpha 128. Keyframes by file (e_k4): hold key 20 then 60 at 2 s rendered at 20 at 0.5 s and 1.0 s and 60 at 2 s (sizes 181/180/541 px wide on a 896 px cropped clip). Only blobs: `PremiereFilterPrivateData` (Motion carries `AQQ=`) and `OpaqueData`/`Blob` params of Lumetri, HSL Mask, Color Space Transform; they were not needed for Motion/Opacity/Crop.

## Objects and fields

- `VideoClipTrackItem` (ClassID 368b0406-29e3-4923-9fcd-094fbf9a1089): `ClipTrackItem/ComponentOwner/Components ObjectRef` = the clip's `VideoComponentChain`; `HeadTransition` / `TailTransition ObjectRef` = `VideoTransitionTrackItem` at its start / end edge.
- `VideoComponentChain` (0970e08a-f58f-4108-b29a-1a717b8e12e2): `DefaultMotion`/`DefaultMotionComponentID` (1) and `DefaultOpacity`/`DefaultOpacityComponentID` (2) are true while the clip has not been edited: Motion and Opacity then exist only as these flags and the chain is empty. When Premiere materialises Motion (any Motion edit) it removes the two Motion flags and adds a component; same for Opacity. `ComponentChain/Components/Component Index ObjectRef` lists components.
- `VideoFilterComponent` (d10da199-beea-4dd1-b941-ed3a78766d50, v9): `Component/Params/Param Index ObjectRef`, `Component/ID` (Motion 1, Opacity 2, others next free, newest-applied effects get a LOWER id but sit FIRST in the chain: applying 18 effects in order gave chain order newest first), `DisplayName`, `Intrinsic` (Motion, Opacity only), `MatchName`, `VideoFilterType` 2, optional `PremiereFilterPrivateData` (BinaryHash blob, 29 of 126 effects: Invert, Lumetri, HSL Mask, VR *, Bend, Levels ...).
- Param element and class (value text always in `StartKeyframe` = `-91445760000000000,VALUE,0,0,0,0,0,0`; the first field is the constant "negative infinity" time):
  - `VideoComponentParam` fe47129e-6c94-4fc0-95d5-c056a517aaf3 float (Premiere native); a4ff2d6e-7ac2-44f8-9d52-17d9ca50e542 float (After Effects-bridge effects, name often missing); cc12343e bool (`true`/`false`); 6e02e8bb int / enum; 0fde4e9f colour (64-bit unsigned text, e.g. 18374966859414896640); 2f2eb0a3 layer reference / uint32; `PointComponentParam` ca81d347 `x:y`, then `,5,4,0,0,0,0` suffix; `ArbVideoComponentParam` 313e54d4 (blob data: Lumetri "Blob", HSL Mask, Color Space Transform).
  - Other fields: `Name`, `ParameterID`, `ParameterControlType`, `LowerBound`/`UpperBound`, `LowerUIBound`/`UpperUIBound`, `DiscontinuousInterpolate` (enums), `UpperUIBound`.
- Units (render-verified): Position and Anchor = fraction of the SEQUENCE FRAME (0..1, centre 0.5:0.5; Premiere's API also reports normalised); Scale percent (100 = native size; uniform), Scale Width percent (used when Uniform Scale off; the bool has `Name` " "); Rotation degrees; Opacity percent 0..100; Crop Left/Top/Right/Bottom percent of the clip, Edge Feather; Blend Mode integer index into the alphabetical list Color(0) Color Burn Color Dodge Darken Darker Color Difference Dissolve Exclusion Hard Light Hard Mix Hue Lighten Lighter Color Linear Burn Linear Dodge Linear Light Luminosity Multiply(17) Normal(18, default) Overlay Pin Light Saturation Screen Soft Light Vivid Light Subtract Divide(26). The second "Blend Mode" param (index 2) is 0, unexplained.
- Motion component params, Index: 0 Position, 1 Scale, 2 Scale Width, 3 Uniform Scale (bool, `Name` blank), 4 Rotation, 5 Anchor Point, 6 Anti-flicker Filter, 7-10 Crop Left/Top/Right/Bottom (legacy Motion crops, unused). Opacity component: 0 Opacity, 1 Blend Mode, 2 Blend Mode (0). Crop component (match `AE.ADBE AECrop`, display Crop, ID next free): 0 Left, 1 Top, 2 Right, 3 Bottom, 4 Zoom (bool), 5 Edge Feather.
- Keyframes (`<Keyframes>` text, entries joined by `;`, each `TICKS,VALUE,TYPE,0,INSLOPE,ININFL,OUTSLOPE,OUTINFL`; points append `,5,4,inX,inY,outX,outY`): TICKS = time in media ticks (254016000000 per second; clip in point 0 in all tests: relation to a trimmed in point is unverified); TYPE 0 = linear, 4 = hold, 5 = bezier (written by `set_keyframe_interpolation`; render: hold verified, linear verified at the 1 s midpoint of a 0-2 s ramp, bezier only compared as text); slopes in value units per second of the adjoining linear segment, influence 1/6 (linear) / 1/3 (outgoing hold, bezier); spatial tangents of a point = delta/6 (out toward the next key, in toward the previous). `StartKeyframe` of an animated param still holds the initial value and is ignored. Premiere's own temporal slope for Position (0.2406) differs from the distance/time my tool writes (0.2236); the render at t=1 s was exact (0.5:0.5) so Premiere recomputes linear segments.
- `VideoTransitionTrackItem` (3eeaed31-f78e-4144-b8e8-077656517181, v6) = one object per transition: `TransitionTrackItem/TrackItem/Start|End` (timeline ticks, End-Start = duration), `Alignment` (ticks from Start to the cut: 121927677274 = 0.48 s for a 1 s transition requested at the cut, all 123 transitions the same), `DisplayName`, `MatchName`, `HasOutgoingClip`, `HasIncomingClip`; 69 of 123 also have `VideoFilterComponent ObjectRef` (the transition's own params, no `Intrinsic`/`ID`) and 31 a `Direction` (e.g. 128 for Inset). Referenced from the outgoing clip as `TailTransition` and from the incoming clip as `HeadTransition`. The 153 transitions found are in `transitions_found.json` (match name -> display name).

## Rules and traps

- Never leave `DefaultMotion`/`DefaultOpacity` set when a Motion/Opacity component is added (the tool removes the flags and component id 1/2).
- A cloned component must not keep the seed's edited values: the tool resets Motion/Opacity/Crop to defaults (DEFAULTS in the tool) when it clones them from a seed.
- `check_refs`: every ObjectRef must resolve; hashed blobs follow the same carrier/reference rule as audio OpaqueData (one carrier per hash).
- Unit trap: set_clip_position default units in the MCP are pixels; the file stores fractions of the sequence frame (0.5:0.5 = centre).
- Premiere stores an animated param's initial value in StartKeyframe but ignores it.
- MCP traps: `HOST_RECOVERY_REQUIRED` after another agent's timeout blocks all writes: wait and retry, never acknowledge. A Premiere restart closes every open project; every run must open its own file first. add_transition at a cut between two fully used clips (no handles) placed the 1 s transition at 4.52-5.52 s with Alignment 0.48 s.
- Applying effects through the QE catalogue is not ordered like the UI: chain Index 0 is the newest effect.

- ROOT CAUSE of the invisible transition: the `VideoTransitionTrackItem` must ALSO be listed in the `VideoClipTrack`'s `ClipTrack/TransitionItems/TrackItems` (`<TrackItem Index="n" ObjectRef="ID"/>`, ascending by Start; the element `TrackItems` is absent when the track has none). Head/TailTransition on the clips alone: Premiere opens the file and ignores the transition. Premiere-made twin: t2_pm.prproj (Cross Dissolve 1 s at the cut of red 5 s + blue; frames 4.6 s / 4.8 / 5.02 / 5.2 / 5.4 s centre pixel R,B = 255,0 / 214,56 / 137,131 / 59,205 / 5,255).
- Alignment for 1 s at 25 fps is 121927677274 ticks (0.48 s less 2726 ticks), Start = cut - Alignment.
- Reverse: NEGATIVE PlaybackSpeed freezes the clip on its last frame; a missing `PlayBackwards` on the VideoClip renders black (the earlier black came from it); In/Out are positions on the reversed media (In' = D - srcOut, Out' = D - srcIn, D = source OriginalDuration); order of In/Out does not matter.
- Frame mapping of a reversed clip: reversed frame k = floor(r / frame) maps to source frame (D/frame - 1 - k) with r = In + t.
- Time Remapping: the keyframe VALUE is source seconds (not a speed), the time is ticks from the clip start; Premiere wrote type 6 and the clip's Out = source duration, End = last key time.
- Do not call add_adjustment_layer / apply_lut on the shared Premiere: both refuse, and add_adjustment_layer was followed by HOST_RECOVERY_REQUIRED for the next write.

## Video effects seed and inventory

- `tests/c9_video_effects/inv_full.prproj` = seed: 126 effects applied by Premiere in 7 batches (18 per clip, clips of inv.prproj). `video_effects.json` = 126 entries (match name, display name, ID, blob flag, params with element, class id, type, control type, ParameterID, default, bounds; `api_name`/`api_default_value` from get_effect_properties for 90 of 126). Apply failures: none. Not applied (skipped on purpose, need analysis, source files or dialogs): Source Settings effects, ARRIRAW Development Settings, Group, Auto Reframe, Warp Stabilizer, Rolling Shutter Repair, Mask, Mask2, Text, Simple Text, Shape (and Motion, Opacity which are intrinsic).
- `video_transitions.json` = all 153 distinct catalogue transitions with params and Direction (123 from trn.prproj, the 30 Iris ... Zoom Blur from trn3a.prproj / trn3b.prproj); `transitions_found.json` name map. Seed for `transition --seed`: trn.prproj has the first 123, trn3a/trn3b.prproj the other 30 (Cross Dissolve, Inset: in trn.prproj).

# Audio: effects from a template, transitions, mute, ducking

Source: `areas/c5_audio.md`.

Tool: `tools/c5_audio.py` (imports fxcodec.py, does not edit it). Tests: `tests/c5_audio/`. Everything below is marked verified only where Premiere opened a file or reported a value.

## Objects and fields

### Clip chain of a clip straight from Premiere (verified by reading TG.prproj, T6.prproj)
- `add_to_timeline` of a stereo WAV writes `AudioComponentChain` with `<DefaultVol>true`, `<DefaultVolumeComponentID>1`, `<DefaultChannelVolumeComponentID>2`, a `ComponentChain/Node` and NO `<Components>` element. Volume and Channel Volume are synthesised by Premiere on load.
- After the FIRST effect is applied through the server, Premiere writes the explicit chain: the three Default* elements are gone, `<Components Version="1">` lists Index 0 = `AudioFilterComponent` "Internal Volume Stereo" (Component ID 1, Intrinsic true, params Mute + Level), Index 1 = "Internal Channel Volume Stereo" (ID 2, Intrinsic true, 32 params), then the effects (IDs 3, 4, ...).
- RULE (found by test): `fxcodec.py add` on a default chain writes the component and its params but the chain has no `<Components>` element, so the component is orphaned: Premiere opened that file (TG_peq / old run) and listed only "Volume", "Channel Volume" for the clip, effect not found. `c5_audio.py add-fx` materialises the explicit chain first (Volume ID 1, Channel Volume ID 2 cloned from the template, Default* removed) and then calls fxcodec.add_effect. Status of add-fx: readback + render verified (see Functions). The template's Volume/Channel Volume values must be reset to 0 dB when cloned (the first test measured +8.7 dB on the left channel because the template author had set Level 0.3 and Left 0.3); `materialize` now resets them.
- Stereo only: the Volume/Channel Volume templates are the stereo ones. A mono clip's chain uses "Internal Volume Mono" (not in the template; unverified).

### Template projects (rebuilt from nothing, Premiere-made)
- `tests/c5_audio/templates/fx_templates.prproj` = T6.prproj: create_project, import tone1k_stereo_10s.wav, create_sequence, add_to_timeline, `apply_audio_effect` x14, `set_effect_property` once per effect, save. Clip item ObjectID 69, chain ObjectID 81, components 97..112.
- apply_audio_effect names that worked (all 14): "Parametric Equalizer", "Graphic Equalizer (10 Bands)", "Dynamics", "Dynamics Processing", "Hard Limiter", "Highpass", "Lowpass", "Channel Volume", "DeEsser", "Multiband Compressor", "DeNoise", "DeReverb", "Vocal Enhancer", "Volume". `list_available_audio_effects` returns 52 names (also Amplify, Bass, Treble, Studio Reverb, Pitch Shifter, Phaser, ...; not applied).
- One parameter set per effect through `set_effect_property` (names as get_effect_properties shows them, values normalised): PEQ "EQ Band 3 Gain" 0.375, GEQ "EQ Band 6" 0.55, Dynamics "Compressor Threshold" 0.5, Dynamics Processing "Output Gain" 0.55, Hard Limiter "Maximum Amplitude" 0.9, Highpass "Cutoff" 0.1, Lowpass "Cutoff" 0.9, DeEsser "Threshold" 0.5, Multiband "Output Gain" 0.6, DeNoise "Amount" 0.5, DeReverb "Amount" 0.5, Vocal Enhancer "Mode" 1.
- Result by script (T6): every effect above has a full blob under its own key (XML ParamList for PEQ 1312 B, GEQ 618, DynProc 962, Limiter 468; binary for Dynamics 60, DeEsser 40, Multiband 428, DeNoise 36, DeReverb 36, Vocal Enhancer 20); Highpass/Lowpass have no OpaqueData (as the notes say). The two Volume/Channel Volume duplicates in the chain: `set_effect_property` by name always hits the first (the default pair at Index 0/1); the second pair (Index 9 "Internal Channel Volume", Index 15 "Internal Volume") keeps the `FactoryPreset` blob (300 B, shared key fccda34e-...138). That is harmless for fxcodec add (FactoryPreset blobs are kept by key) but `fxcodec.py list` crashes on this template (`paramlist()` ValueError: FactoryPreset has no ParamList). Fix needed in fxcodec.py (see Not done).
- The template has TWO "Internal Volume" kinds: Index 0/1 explicit intrinsic ones (IDs 1/2) and 9/15 added ones. `c5_audio.py` picks the intrinsic ones for materialize and skips intrinsic ones when adding an effect named Internal*.
- Enhance Speech: NOT in the server's effect listing, so no es_template.prproj can be made through it. Not possible via server (unverified whether apply_audio_effect("Enhance Speech") is refused; not tried).

### AudioTransitionTrackItem (captured, TR_after.prproj; verified by render)
- ClassID 23f687b6-9c5a-42f4-bea1-e7b3e28e7082 for ALL three types. Children: `TransitionTrackItem` (`TrackItem` with Node/ID, Start (omitted = 0) and End in timeline ticks; `HasOutgoingClip`, `HasIncomingClip`, `DisplayName`, `MatchName` = type name, `Alignment`), `AudioChannelLayout` `[{"channellabel":100},{"channellabel":101}]`, then type fields.
- Head (fade in) one-sided: HasIncomingClip true, HasOutgoingClip false, Alignment 0, Start = clip start. Tail (fade out): HasOutgoingClip true, HasIncomingClip false, Alignment = length, End = clip end.
- Type fields: Constant Power none; Constant Gain `<FadeShapeType>0</FadeShapeType><FadeShapeValue>0</FadeShapeValue>`; Exponential Fade `<FadeShapeType>0</FadeShapeType><FadeShapeValue>-35</FadeShapeValue>`.
- Durations: Premiere rounds to whole frames of the 25 fps sequence: 0.5 s requested -> 0.52 s (13 frames), 1.5 -> 1.52; 1, 2 exact. The clip gets `<HeadTransition ObjectRef>` / `<TailTransition ObjectRef>`; the track lists the object under TransitionItems.
- The earlier note that a one-sided fade on an edge without a neighbour is silently dropped did NOT apply: four one-sided fades on clips with no neighbour were all written (`transitionsAdded 1`).

### Server behaviour met (version 1.31.0)
- Node ids are not stable between projects: the audio clip of the first clip on A1 was 000f4244 in one project and 000f4242 in another. Read them with get_full_sequence_info (`myrun.py` step `_discover` sets `$A<track>_<clip>`).
- `open_project` of a path that is already open in Premiere returns the in-memory project, not the file on disk: use a new file name for each written test file (TG_peqB etc).
- `create_sequence` uses a 4K 25 fps default preset; its audio tracks are stereo.
- `export_sequence` with the preset `tests/c5_audio/wav48_16.epr` (copied from tests/c6_export/presets) writes a 16 bit 48 kHz WAV; no AME needed.
- `list_available_audio_transitions`: Constant Power (0), Constant Gain (1), Exponential Fade (2).
- HOST_RECOVERY_REQUIRED appears between runs when other agents' calls end uncertain. It is a human review step: never acknowledge it, wait and retry.

## Rules and traps

- A clip straight from `add_to_timeline` has no explicit components; adding an effect by file needs the explicit chain first (see above).
- Do not re-open a path Premiere already has open; save test files under new names.
- The shared Premiere restarted once during the session (plug-in scan screen): project state of other runs is lost; every run starts with create_project/open_project of its own file.

# Graphics, titles, captions

Source: `areas/c7_graphics_captions.md`.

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

# Markers, colour labels, metadata

Source: `areas/c8_markers_metadata.md`.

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

## Rules and traps

- A server-side lock `HOST_RECOVERY_REQUIRED` (also set by `set_metadata` of Scene/Shot/Comment and by `add_marker` with a timeline node id, even with a valid id) stops every write call of every agent after ANY call whose outcome is unknown (for example `add_marker` with a node_id that does not exist: "Clip not found" + receipt outcome `unknown`). It is shared by all agents. Do not send such calls. Waiting works: other agents clear it. Never replay a call that failed that way.
- `save_project_as` refuses an existing output name: use a new name each run (no overwrite).
- Times given to Premiere are snapped to the sequence frame (add_marker 1.5 s duration at 25 fps came back 1.52 s end; the marker start 3.5 came back 3.52). Marker times by file: use `--fps` to snap like Premiere.
- The Markers list is rebuilt by sorted GUID; an empty marker set has no list element.

# Export, presets, Media Encoder

Source: `areas/c6_export.md`.

## Export recipe for other agents

One command (Mac side, from any folder; Premiere on Windows; verified 26 Nov 2026, Premiere 26.5.3):

    python3 ROOT/premiere-decode/tools/c6_export.py render 'C:\adobe_decode\<area>\X.prproj' OUT.mp4 h264 --local LOCALDIR [--seq "Sequence name"]

- It runs `open_project` (X.prproj, its active sequence; `--seq` calls set_active_sequence), then `export_sequence` (blocks until done, 15 s of 720p H.264 takes a few seconds), then copies `OUT.mp4` from the project's Windows folder to LOCALDIR with scp. Prints the local path. Needs no `source win_env.sh` (the tool reads it).
- Short preset names: `h264` (Match Source High bitrate), `h264_med`, `hevc`, `prores` (422), `prores_hq`, `dnxhr` (SQ 2K 25), `wav` (48 kHz 16 bit), `aiff`, `png`/`tiff`/`jpeg` (sequence). The extension of OUT must fit the preset: .mp4, .mov (prores), .mxf (dnxhr), .wav, .aif, .png/.tif/.jpg. Or pass any .epr: a Windows path, or a LOCAL .epr file (copied next to the project).
- System presets live in `C:\Program Files\Adobe\Adobe Premiere Pro 2026\MediaIO\systempresets\<FourCC_FourCC>\<name>.epr` (537 files; same set under Media Encoder 2026). `get_encoder_presets` lists them with paths.
- The raw MCP route is the same two calls: `open_project {"path":...}` then `export_sequence {"output_path":..., "preset_path":..., "overwrite":true}` `export_sequence` reports `verified:false / committed_unverified` when ffprobe cannot be reached from the Windows side: that is normal, the file is written; ffprobe it on the Mac.
- Trap: a failed call (any agent's) leaves `HOST_RECOVERY_REQUIRED` and every write then refuses. Acknowledging it is a human review step and is NOT done by the tool: `render`/`batch` wait 180 s and retry (up to 6 times); the lead clears it. Calls that failed here and left it set: HEVC export (Error -1), `export_sequence_review_frames`, a preset with an invalid ParamArbData checksum.
- Export acts on the ACTIVE sequence of the project just opened; always let the same run open the project first.

## Media Encoder from the shell on Windows (verified 26 Nov 2026, Media Encoder 2026 26.x)

    python3 ROOT/premiere-decode/tools/c6_export.py ame 'C:\adobe_decode\<area>\X.prproj' "Sequence name" OUT.mp4 PRESET --local DIR
- Windows form of the launch command: `"C:\Program Files\Adobe\Adobe Media Encoder 2026\Adobe Media Encoder.exe" --console es.processFile C:\adobe_decode\c6_export\ame\run.jsx`. Started from ssh it has no desktop: it must run in the signed-in session, so the tool registers the ONE scheduled task `adobe_decode_ame` (user m, `-LogonType Interactive -RunLevel Limited`, `-Force`) with that action and `Start-ScheduledTask`s it. The AME process then lives in session 1 (verified: SessionId 1).
- The script calls `app.getExporter().exportSequence(PROJECT, OUT, PRESET.epr, false, false, 0, 0, "<sequence name>")` and logs the return value to a file. **All three paths must be Windows paths with backslashes (escaped `\\` inside the .jsx string).** With `C:/...` forward slashes AME logs `FileDataSource ctor: GetFileSize() failed` / `ProjectLoad invalid` and `exportSequence` returns `false` after 2 s. Return `true` = encode ran; the output file appears within seconds (15 s 720p: ame_out2.mp4 3.7 MB, no minutes-long project load as on the Mac). Return `false` also for HEVC (no encoder, see Rules).
- AME has no main window after this launch (`CloseMainWindow` does nothing). A second `Start-ScheduledTask` while AME runs starts nothing and the script is silently ignored (same PID, no log). Between runs the tool stops the AME process it started (PID in `pid.txt` in the project folder; only that PID), waits 14 s, then launches again: three kill-then-launch cycles all ran their script (the Mac crash-record problem did not show up).
- The first launch after a reboot shows an "Scanning Audio Plug-ins" window; the script still ran 2 s after start.
- AME encodes from the project FILE on disk (not Premiere's open state): save first. It does not take the Premiere host lock, so `ame` runs in parallel with other agents' Premiere work and does not leave `HOST_RECOVERY_REQUIRED` when a preset fails.
- Image sequences: output names are `<stem><frame number>.<ext>` (stem `b_jpeg_q30` -> `b_jpeg_q30000.jpg`, 375 files for 15 s at 25 fps). The tool waits for the total size of `<stem>*<ext>` to stop growing.
- AME log: `%USERPROFILE%\Documents\Adobe\Adobe Media Encoder\26.0\logs\Adobe Media Encoder Log.txt` (contains the signed-in account name: never copy it into a file).

## Objects and fields (.epr)

An .epr is XML, `<PremiereData Version="3">`, NOT gzip, CRLF line endings, tab/space mixed indentation. Layout: preset header elements, then flat top-level objects linked by ObjectRef (like a .prproj):
- Header: `PresetName` (localisation key `($$$/AME/EncoderHost/Presets/<PresetID>/PresetName=Text)` or plain text; plain text works), `PresetComments`, `PresetID` (GUID; plain GUID, a fresh random one loads), `ExporterClassID` (FourCC as int: H.264 1313424203 = 'NICK'; QuickTime 1061109567 ...), `ExporterFileType` (FourCC int; H.264 1211250228 = 'H264'; ProRes 1299148630 = 'MooV'), `DoAudio`, `DoVideo`, `DoEffects`, `DoCaptions`, `DoMetadata`, `StandardFilters` (UseFrameBlending, CropType..., `UseMaximumRenderQuality`, `UsePreview`), `ExportXMPOptionKey`, `FolderDisplayPath`, `ExportParamContainer ObjectRef`.
- `ExporterParamContainer` (ClassID 5c20a4a5-5e7c-4032-85b8-26ad4531fe7b): `ParamContainerItems/ParamContainerItem Index ObjectRef`. `ExporterParam` objects hold one parameter each; ParamType 8 = group (child container in `ExporterChildParams`), 10 = root.
- `ExporterParam` ClassID by value type: 9f049ab7-... (ParamType 2 int, 8 group, 10 root), d0f6b8af-... (1 bool, 7 button), 018cf63d-... (3 float, written with 21 digits, e.g. `0.005000000000000000104083`; Adobe also writes `10.` for 10), 8def7863-... (4 int64: frame rate), 8d9836e8-... (11 ratio `"num,den"`, pixel aspect), a43ab77d-... (6 string), b93e10ab-... (9 arb data: base64 + `Checksum`).
- Fields of an ExporterParam: `ParamIdentifier` (the stable key, e.g. ADBEVideoWidth; use this, not ObjectIDs), `ParamValue` (absent = 0 / false / empty), `ParamMinValue`, `ParamMaxValue`, `ParamType`, `ParamOrdinalValue` (order inside its group), `ParamIsHidden`, `ParamIsDisabled` (the UI greys it: the value is then derived), `ParamAuxValue` (codec name text), `ParamArbData Encoding="base64" Checksum="N"`.
- 92 parameters in the H.264 Match Source preset (counting groups): 12 audio + 36 video + HDR/VR + multiplexer + captions.

### Parameter map (verified = export + ffprobe unless noted; presets: tests/c6_export/presets/*.epr; dump: `c6_export.py dump X.epr`)
| identifier | type | meaning / units | allowed | status |
|---|---|---|---|---|
| ADBEVideoWidth / ADBEVideoHeight | int | frame size in pixels | 16..16384 / 16..8192 | verified H.264 (640x360 from a 1280x720 sequence), ProRes, DNxHR 1280x720 (preset said 2048x1080: honoured). Ignored when ADBEVideoMatchSource bit 0 is set (see below) |
| ADBEVideoFPS | int64 | ticks per frame = 254016000000 / fps (25 fps 10160640000, 29.97 8475667200) | 1..254016000000 | NOT honoured: 24, 29.97, 30, 50 in an H.264 preset all exported 25 fps from a 25 fps sequence, in Premiere `export_sequence` and in AME `exportSequence`, also with the param enabled and bit 1 of MatchSource cleared. Frame rate follows the sequence. Change the sequence rate (`set_sequence_frame_rate`) instead: untested |
| ADBEVideoCodec | int | video codec FourCC: 'avc1' 1635148593 (H.264), ProRes apco 1634755439 Proxy, apcs 1634755443 LT, apcn 1634755438 422, apch 1634755432 HQ, ap4h 1634743400 4444; DNxHR 1096180840 ('AVdh') | | verified for the five ProRes (ffprobe profile Proxy/LT/HQ) |
| ADBEVideoResolution | int | DNxHR family code (1018 in "DNxHR SQ"); other DNxHR levels not tested | | unverified |
| ADBEVideoBitrateEncoding | int | H.264/HEVC rate mode, 0..3 | | 1 = average bitrate that follows the target (6 Mbps target gave 5.94 and 6.3 Mbps; 1 and 1.5 Mbps targets gave 0.99 and 1.485). 0 gave 3.6 Mbps and 2 gave 2.5 Mbps at the same 6 Mbps target on this content: not the target. Names of 0/2/3 unverified |
| ADBEVideoTargetBitrate / ADBEVideoMaxBitrate / ADBEVideoMinBitrate | float | Mbps (megabit per second, decimal) | 0.192..50 (H.264) | Target verified with mode 1 |
| ADBEVideoQuality | int | JPEG quality (jpeg preset), MOV quality | 0..100 | see JPEG row in Functions (file size) |
| ADBEVideoBitDepth | int | PNG/TIFF/ProRes bit depth code (8 in PNG/TIFF; 4 in ProRes = ?) | | unverified |
| ADBEUseAlpha | bool | image sequence with alpha | | unverified |
| ADBEStillSequence | bool | true = image sequence (one file per frame) | | read only fact |
| ADBEVideoMPEGProfile / ADBEVideoMPEGProfileLevel | int | H.264 profile code (1 and 3 seen), level x10 (41, 42) | | unverified (the H.264 export ffprobes "High" level 42 with the system preset) |
| ADBEMPEGKeyframeRate | int | keyframe distance in frames (72 or 90) | 1..300 | unverified |
| ADBEAudioCodec | int | audio codec FourCC: 1094796064 = 'AAC '; 0 = uncompressed PCM | | verified (AAC in mp4; PCM in wav/aif/mov) |
| ADBEAudioRatePerSecond | int | sample rate in Hz | 8000..192000 | verified 44100, 48000, 96000 (H.264 AAC, WAV, AIFF, ProRes PCM) |
| ADBEAudioNumChannels | int | channel count; negative values (down to -51) are layout codes | 1, 2 verified | verified 1 and 2; layouts unverified |
| ADBEAudioBitrate | int | AAC bitrate in kbit/s per file | 16..640 | verified: 96 -> 93.6 kbit/s |
| ADBEAudioSampleType | int | PCM sample format: 0 = 8 bit unsigned, 1 = 16 bit, 2 = 24 bit, 3 = 32 bit integer, 4 = 32 bit float | 0..4 | verified in WAV (pcm_u8, s16le, s24le, s32le, f32le) and AIFF (24 bit, 32 bit) |
| ADBEVideoMatchSource | button + arb data | uint32 bitmask (little endian) in `ParamArbData` base64, with `Checksum`. bit 0 set = frame size follows the sequence; bit 1 = frame rate follows. Values seen: 0x7f (DPX), 0x6000007f (H.264 Match Source), 0xff600000 (QuickTime Match Source), 0x06 (H.264 fixed size), 0x04 (HEVC fixed), 0x1d (ProRes: bit 0 set) | | bit 0 verified: ProRes 0x1d ignores width, with 0x04 honoured; PNG/TIFF/JPEG templates ignore width until their arb data is replaced. Other bits unknown |
| ADBEAudioChannelConfiguration | arb data | base64 JSON `{"mChannelLayoutVector":[[{"channellabel":100},{"channellabel":101}]],...}`, 100/101 = L/R | | readable, not edited |
| ADBEExportColorSpace, ADBEVideoGraphicsWhiteLuminance, HDR10 params, ADBEVideoVR*, ADBEDolby_* | various | colour / HDR / VR / Dolby switches | | unverified, left at preset values |

### Checksum of arb data
`Checksum` of ParamArbData is a 32 bit value, not CRC32/Adler32/MD5/SHA1 of the bytes or of the base64 text (tested). For the 4 byte values seen: 7f000000 -> 546147725, 7f600000 -> 550866317, 06000000 -> 3096284557, 7f640000 -> 550276493, 04000000 -> 2492304781, ff600000 -> 13995405, 1d000000 -> 1418562957. A preset whose MatchSource data was set to 00000000 with the OLD checksum was refused by Premiere ("Unknown Error", export fails); the same edit with a (data, checksum) pair copied from another preset (04000000 / 2492304781) was accepted. So the checksum is checked, or all-zero data is invalid: UNRESOLVED which. The builder only writes pairs that occur in Adobe presets.

## Presets: builder and delivery check (verified 26 Nov 2026)

Blocking assumption "a hand-edited .epr loads without cache or checksum": TRUE for ParamValue edits. A copy of Adobe's H.264 preset with bitrate/mode edited exported at 0.99 Mbps (original 2.94); `ParamArbData` is the one place with a checksum (see above). PresetID may be replaced by a random GUID and PresetName/PresetComments by plain text: exports worked (builder output exported in Premiere and AME). No preset cache entry is needed: the preset is passed by file path.

    python3 tools/c6_export.py build SPEC.json OUT.epr      # refuses to overwrite
    python3 tools/c6_export.py check FILE SPEC.json          # ffprobe + loudness; exit 1 on FAIL
    python3 tools/c6_export.py dump X.epr [-g]               # identifier, type, value, range
Base presets are not shipped. `build` reads Adobe's own system preset from the installed apps: `--adobe-dir DIR` or env `ADOBE_DECODE_ADOBE_DIR`, else the newest Adobe Media Encoder or Premiere Pro under /Applications (macOS) or C:\Program Files\Adobe (Windows), in `MediaIO/systempresets/<FourCC_FourCC>/<name>.epr` (macOS: inside `<app>.app/Contents/`). Bases: h264 High Quality 720 HD, hevc HD 720p, prores Apple ProRes 422 LT, dnxhr DNxHR SQ 2K 25, wav Waveform Audio 48kHz 16-bit, aiff AIFF 48kHz, png/tiff/jpeg Sequence (Match Source). Output is always CRLF. Verified 27 Nov 2026 on macOS with the 2026 and 2027 apps: output identical to the former copied templates. The Windows lookup branch has not run. Spec keys: `codec` (h264 hevc prores dnxhr wav aiff png tiff jpeg), `width`/`height`, `bitrate_mbps` (+`rate_control` vbr1 default; cbr/vbr2 map to 0/2, semantics unverified), `audio_bitrate_kbps` (AAC), `profile` (proxy lt 422 hq 4444 for prores), `quality` (jpeg 0..100), `sample_rate`, `channels`, `audio_bit_depth` (8 16 24 32 float; wav aiff prores dnxhr), `raw` {identifier: value} for anything else. `fps` is accepted by `check` only: not settable (see ADBEVideoFPS). Check keys: the same plus `duration_s`, `bitrate_tol`, `loudness` {target_lufs, tolerance_lu, max_true_peak_dbfs} (ffmpeg `ebur128=peak=true`).

Each spec value proven by ffprobe on a render of the built preset (Premiere `export_sequence` or AME): see tests/c6_export/specs/*.json and ffprobe_summary.txt.
| spec | result |
|---|---|
| h264 640x360, 1.5 Mbps, AAC 44100 Hz mono 96 kbit/s (preset edited by script) | 640x360, 1.485 Mbps, 44100, 1 ch, aac: PASS |
| h264 960x540 AAC 48000 2ch, mode 1, target 6 | 960x540, 5.94 Mbps: PASS; mode 0 3.6, mode 2 2.5 Mbps (not target) |
| prores hq 640x360, PCM 24 bit 48000 2ch (AME) | prores HQ, 640x360, 48000, 2: PASS |
| dnxhr 1280x720 (template says 2048x1080) | dnxhd DNXHR SQ 1280x720: PASS |
| wav 24 bit 96000 2ch; wav 16 bit 44100 mono; 8/32 bit/float | pcm_s24le 96000; pcm_s16le 44100 1ch; pcm_u8, pcm_s32le, pcm_f32le: PASS |
| aiff 24 bit 44100 mono | pcm_s24be 44100 1ch: PASS |
| png 320x180 (needs the MatchSource pair swap) | 320x180 png frames: PASS; without the swap 1280x720 |
| tiff 320x180 | tiff 320x180 (swapped); 1280x720 without the swap |
| jpeg 640x360 quality 30 | mjpeg 640x360; frame 21 KB vs 40 KB at 1280x720 q30 |
| hevc 640x360 1.5 Mbps | NOT RUN: HEVC export fails on this machine (Premiere Error -1, AME returns false) |
Loudness: `check` on a 15 s export gave integrated -30.5 LUFS, LRA 0.7, true peak -29.2 dBFS (ffmpeg ebur128); not cross-checked against a second tool.

## Rules and traps

- HEVC export fails here (Premiere `export_sequence`: "Error: -1", AME `exportSequence`: false) with the unmodified system preset; do not try it: the failure leaves HOST_RECOVERY_REQUIRED for every agent.
- HEVC cause (checked 27 Nov, Windows machine): the hardware encoder is present and works at driver level: NVENC session on the RTX 2080 Ti (driver 610.47, NVENC API 13.1) lists H.264 (6bc82762) AND HEVC (790cdc88) (script tests/c6_export/nv.ps1, ctypes-free C# via Add-Type). AME encodes H.264 on it ("Hardware Encoding, Nvidia Codec"). There is NO software HEVC encoder in Premiere or Media Encoder 2026 (only mc_enc_avc, mp2v, mp4v, aac, dv100; no hevc dll), and Windows HEVC system presets carry EncodingPerformanceParam absent (= software) with EncoderNameParam 1 or 4. Two AME runs with Performance=1 (hardware) and EncoderName 4 / 1 (presets/b_hevc_hw.epr, b_hevc_hw2.epr) still return false with no log line. So: not a missing GPU encoder; the Adobe HEVC path fails before encoding (ExporterMPEG4 strings: "Failed to create encoder" / "Unsupported encoder"). Root cause inside Adobe's HEVC path NOT pinned; open: the Microsoft HEVC Video Extension is not installed (Get-AppxPackage *HEVC* empty), unverified as the cause.
- A preset whose ParamArbData was changed without a valid checksum makes Premiere fail the export with "Unknown Error" and sets the recovery flag.
- Image-sequence exports through `export_sequence` report FAIL ("did not write ...png (No Error)") because the server looks for the exact file name; the frames ARE written as `<stem>NNN.ext` (stem + 3 digits through Premiere; stem + 3 digits through AME: `b_jpeg_q30000.jpg`). Do not treat that FAIL as a failed render. Every frame of a 15 s clip is a file: a TIFF at 1280x720 was 1.4 GB; use a small width and short sequences.
- Presets whose ADBEVideoMatchSource bit 0 is set (ProRes, PNG, TIFF, JPEG templates, the "Match Source" presets) ignore ADBEVideoWidth/Height. Swap the arb data for a pair from a fixed-size preset (builder does).
- Frame rate in the preset is ignored; the sequence rate wins.
- Premiere may switch the active project between your `open_project` and your export (another agent): the tool retries; always open and export in the same run.
- `scp` of a path with spaces from `C:\Program Files` fails (No such file); copy the preset with PowerShell `Copy-Item -LiteralPath` into your folder first, then scp.
- AME: Windows paths with backslashes in the .jsx; one launch per AME process; stop the process you started before the next launch.

## Interchange exports (27 Nov 2026; sequence of 3 video + 4 audio clips with a gap, tests/c6_export/X_*)

| function | result | status |
|---|---|---|
| export_as_fcp_xml + import_fcp_xml (mode new_project) | X_seq.xml (xmeml 4, duration 675 frames, 25 fps) read with `c6_export_more.py xml-summary`: video clips 0-75, 325-375, 425-675 frames, tone on 75-325 (audio exploded to mono tracks 2,3). Imported into new project X_imp.prproj: same sequence id/name, clips at 0-3 s, 13-15 s, 17-27 s on V1/A1 and tone 3-13 s on A2, identical to the source project's readback | readback (clip count and timings equal) |
| export_omf | X_seq.omf 5.9 MB OMFI (Bento) with 8 encapsulated mono AIFC files (4 x 5.042 s, 4 x 10.042 s = source length + 1 frame) and omfLog (25 fps, ProTools offset 0). Premiere cannot import OMF | parsed only (`c6_export_more.py omf-summary`); region timings inside the OMF not decoded; not imported |
| export_aaf | CEP backend has no AAF export; the server refuses before Premiere (pr3 call quoted in the function table); no export_aaf_uxp tool on this server | not possible (this host) |
