# c2b_cut_editing: clips on the timeline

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

## Functions

Status: readback = Premiere opened a file written by the tool and listed the value; render = measured in an AME export; structure = the tool's output has the same objects and fields as the Premiere-made after-file (prproj_compare), not opened; unverified = written, not opened.

| function | how captured | what it writes | tool command | status | proof files |
|---|---|---|---|---|---|
| place (add to timeline / overwrite / insert) | `add_to_timeline`, B1_empty -> B2_a -> B3_ab | 11 objects + Link per clip (see Objects), track lists, sequence source OriginalDuration | `place IN OUT --master NAME --start S [--vtrack N --atrack N --in S --out-s S]` | readback (Q3: V1+V2, A1+A2, 3 clips, trimmed source in 1 s, listed at the right times, each V/A pair reported "linked") and render (export 1-4 s of Q3: picture = burned-in source time 1.0 s at export 0 s, 3.0 s at 2 s; 1 kHz tone at source level, 3.00 s). Same objects as Premiere's (B3_ab vs P2b: only IDs/GUIDs differ) | B3_ab, P2b, Q3, xq3.mp4, re1.jsonl |
| move in time | `move_clip` (B3_ab -> M1_move) | Start/End of THAT item only (its linked partner does not move); OriginalDuration | `move IN OUT --clip ID (--to S/--by S) [--no-linked]` | readback + render (W8: second half of a split moved to 12 s) | M1_move, W8, xw8.mp4 |
| move to another track | `move_clip_to_track` (M2_movetrack) | item leaves the old track list, joins the new one; the Link object is DELETED (entry + object) | `move ... --track N` (tool keeps the Link; Premiere's tool drops it) | structure; not opened | M2_movetrack |
| trim (in / out) | server `trim_clip` and `set_clip_duration` fail here ("physical media duration could not be verified": no ffprobe on the Windows host); derived from split | per-use clip InPoint/OutPoint (ticks) and item Start/End; with anchor start the end follows | `trim IN OUT --clip ID [--in-by S] [--out-by S] [--anchor start/end]` | readback (Q3 in = 1 s, W8 out -1 s) + render (Q3 in = 1 s) | Q3, W8, xq3.mp4 |
| rename | `rename_clip` (M3_rename) | `SubClip/Name` of the item only | `rename IN OUT --clip ID --name T` | readback (W8: video clip listed as renamed_by_file) | M3_rename, W8 |
| enable / disable | `enable_disable_clip` (M4_disable) | `ClipTrackItem/IsMuted` true after SubClip; enabled = element absent (audio item: same place, unverified) | `enable IN OUT --clip ID --off/--on` | structure; readback pending (V_W8 run not completed) | M4_disable, W8 |
| split (razor) | `split_clip` (S1_split_v), `razor_all_tracks` (S2_razor) | first part keeps the original objects (End, OutPoint cut); second part = new item + SubClip + per-use clip (InPoint = in + offset, new ClipID) + chain; razor on a linked V+A pair also creates a new Link for the second parts; split on ONE track only leaves the first part's Link and gives the second part none (tool: `--no-linked`) | `split IN OUT --clip ID --at S` | readback + render (W8: B split at 10 s, second half in 4 s, shown at the right place; digits 4 and 6 of the source picture appear at export 0 s and 2.9 s) | S1_split_v, S2_razor, W8, xw8.mp4 |
| ripple delete / remove | `ripple_delete` (S3_rippledel) | deletes item, SubClip, per-use clip, SecondaryContents, chain, the Link and track-list entries of the family; later items on the tracks shift earlier by the length. `remove_from_timeline` (no ripple) capture queued, not run | `delete IN OUT --clip ID [--ripple]` | readback + render (W8: first half deleted, rest moved to 8 s) | S3_rippledel, W8 |
| lift / extract | `lift_selection`, `extract_selection` with sequence in 1 s / out 3 s (X1_lift, X2_extract) | = split at in and out on the targeted tracks (V1, A1-A4), delete the pieces inside (family), extract also shifts later items left; links of the surviving halves: new Link for the second pieces | `lift` / `extract IN OUT --from S --to S` | structure (item times identical to X1/X2); not opened | X1_lift, X2_extract |
| unlink | `unlink_selection` (L1_unlink) | deletes the Link object and its list entry; nothing else | `unlink IN OUT --clip ID` | structure; not opened | L1_unlink |
| link | none captured | new Link object + list entry (same shape) | `link IN OUT --clip ID --clip ID2` | unverified | |
| duplicate | `duplicate_clip` (D1_dup) | new V+A items on the free tracks above, new Link, new Node IDs, ClipIDs, item GUID. The server's tool also writes InPoint/OutPoint on the MASTER clip streams (its temporary marks): not needed | `duplicate IN OUT --clip ID --to S [--vtrack N --atrack N]` | readback (W8: copy at 20 s on V2/A2, linked pair) | D1_dup, W8 |
| replace | `replace_clip` with a video-only item (X3_replace) | delete + overwrite: a NEW track item (new Node ID) with SubClip -> new MasterClip + Name = new clip name, new per-use clip on the new clip's source; the old Link is gone; the audio partner stays | `replace IN OUT --clip ID --master NAME [--in S]` | unverified (V_Z2 run not completed) | X3_replace |
| slip / slide / roll | server tools need ffprobe: fail, nothing applied (and leave the server in HOST_RECOVERY_REQUIRED, avoid) | slip: per-use InPoint and OutPoint shift, Start/End unchanged. roll: End of clip and Start of the next move, InPoint of the next and OutPoint of the clip move. slide: clip Start/End move, previous End/OutPoint and next Start/InPoint follow | `slip` / `roll` / `slide IN OUT --clip ID --by S` | unverified (time arithmetic, same fields as split/trim) | T_slip, T_roll, Y2 |
| speed / reverse | server tools `speed_change`, `reverse_clip`, `set_clip_speed_qe` unavailable by design. Captured by importing FCP XML with a Time Remap filter (import_fcp_xml new_project) | per-use VideoClip and AudioClip `Clip/PlaybackSpeed` after ClipID (2 = 200 percent, 0.5 = 50 percent, -1 = reverse at 100 percent); reverse writes InPoint = source end, OutPoint = 0 (In > Out). The import also put the same PlaybackSpeed on the master-level clips. Relation of In/Out/End to speed NOT yet resolved: the first XML (timeline length given as source/speed and out = source frames) came out with End = source / speed and OutPoint = out x speed, i.e. the importer multiplies; a second XML set (SP2_*, built so In/Out/End are consistent) was run but not analysed | none yet | unverified; not written by the tool | SPD_s100, SPD_s200, SPD_s50, SPD_rev100, spd*.xml, SP2_* (on Windows, not copied back) |
| freeze frame | server `freeze_frame` / `create_source_freeze_frame` decode with ffmpeg, absent on the Windows host; result would be an imported still, not a clip property | | | not possible here (and belongs to import) | |
| poster frame | server `set_poster_frame` unavailable by design | the field is `VideoClip/PosterFrame` (0 in files written by the FCP import); units unknown | | not possible via the server; unverified | SPD_s200 |
| clip duration | `set_clip_duration` fails (no ffprobe) | = trim out (see trim) | `trim --out-by` | see trim | |
| paste attributes | not captured | copies the effect stack of a clip onto another (components/params: see c9, c5) | | unverified, not done | |

## Rules and traps

- `move_clip` of a linked clip moves only the clip you name; `move_clip_to_track` drops the Link. The tool moves the family by default (`--no-linked` for Premiere's behaviour).
- `trim_clip` needs exactly one of new_in_seconds / new_out_seconds per call.
- `replace_clip` refuses an item with audio (it would overwrite the audio track); needs a video-only item.
- HOST_RECOVERY_REQUIRED from the server: another caller's uncertain operation blocks every call until someone inspects and acknowledges it (`inspect_operation_recovery`, `acknowledge_operation_recovery` with reviewed true). An agent may not acknowledge on its own; retry loop `tests/c2b_cut_editing/retry.sh`.
- Duplicate sequence GUID across open projects: a readback after `open_project` may report a project that shares the sequence GUID. Use clip times that differ from the base project.

## Not done

- Readback of a file written by the tool, not yet run (queued, stopped by the usage limit): disabled clip, replace (V_Z2), lift / extract, slip / roll / slide (V_* files are on the Windows host, steps `tests/c2b_cut_editing/ri.json`).
- `remove_from_timeline` (non-ripple remove) capture: `rg.json`.
- Speed / reverse: analyse SP2_* (on Windows `C:\adobe_decode\c2b_cut_editing\SP2_*.prproj`, log `tests/c2b_cut_editing/rh.jsonl`), then add `speed` to the tool and read back with `get_clip_speed`.
- Mono audio source on a stereo track, nested sequences, clips with effects (split clones components; carriers become references, untested), transitions on cut edges, multichannel recorder files.
- Paste attributes, link capture, freeze frame, poster frame.
- Edit decisions the tool takes that Premiere's tools do not: move keeps the Link when changing track; move and trim follow the linked partner.
