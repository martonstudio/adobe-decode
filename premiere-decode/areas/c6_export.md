# c6_export: export, presets, Media Encoder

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

## Functions
| function | how captured | what it writes | tool command | status | proof |
|---|---|---|---|---|---|
| export_sequence | server call | output file; the project is unchanged | `c6_export.py render` | render | out/*.mp4 (ffprobe_summary.txt) |
| export_and_verify | server call 28 Nov (pr2_c6), contract h264 1280x720 25 fps 5 s | output file + the server's own ffprobe check; project file unchanged | `c6_export.py render` (same file, by-file equivalent; check with ffprobe) | changes nothing: compare of the saved project against an open+save control = only save noise (build stamp, paths, open-sequence list, MasterClipChangeVersion, source-track patch flags). Render proven: ffprobe of ev.mp4 = h264 1280x720 25/1, aac 48000 2 ch, 5.000 s, 3 691 555 bytes (identical to the `render` command's rn.mp4). Server's check half: without ffprobe on PATH the call returns `DELIVERY_CHECK_FAILED: rendered artifact needs review` (stage conformance: `ffprobe was not found on PATH`, file written); with ffprobe's folder put on the server's PATH it returns outcome verified, 5 of 5 checks pass | pr2_c6/ev.mp4, ev.jsonl, ev2.mp4, ev2.jsonl, out/rn.mp4 |
| export_frame | server call, 2.5 s | one PNG, 1280x720, straight alpha (hasAlpha true) | server only | render | fn/frame.png deleted, ffprobe: png 1280x720 |
| add_to_render_queue | server call, start_batch true, h264 system preset | AME queue job (AME state, not the .prproj); AME wrote the output | `c6_export.py render` | changes nothing: project compare = only save noise and timeline patch flags. render: atq.mp4 ffprobe h264 1280x720, 5.000 s | pr2_c6/atq.mp4, atq.jsonl |
| start_batch_encode | server call (no arguments) | asks AME to start its queue | none | changes nothing: project compare = save noise only. Returns an accepted handoff only | pr2_c6/sbe.jsonl |
| encode_project_item | server call, item clipA_720p25_5s.mp4, start_batch true | AME job; output file | `c6_export.py render` | changes nothing: compare = save noise only. render: epi.mp4 ffprobe h264 1280x720, aac, 5.000 s | pr2_c6/epi.mp4, epi.jsonl |
| encode_file | server call, external clipA, in 1 s out 3 s, start_batch true and false | AME job on a file outside the project; output file | `c6_export.py render` | changes nothing: compare (start_batch false run, after the restart control) = save noise only. render: enf.mp4 ffprobe h264 1280x720, aac, 2.000 s. Observation: in the start_batch true run the encode call returned ok and the file was written, the `save_project` right after it timed out at 60 s and left HOST_RECOVERY_REQUIRED (Premiere stopped answering; restarted by the lead) | pr2_c6/enf.mp4, enf2.jsonl |
| export_sequence_job_start | server call, h264 system preset | async AME job of the active sequence; returns a job id | `c6_export.py render` | changes nothing: compare = save noise only. render: jst.mp4 and job.mp4 ffprobe h264 1280x720, 5.000 s | pr2_c6/jst.mp4, job.mp4, jst.jsonl |
| get_export_job_status | polled in the SAME server process that started the job (job.py) | read only | none | changes nothing: first poll after 10 s = `completed`, progress 100, elapsed 10 s. A job id from an earlier server process: `status unknown, reason server_restarted` | pr2_c6/job.py, job.mp4 |
| get_render_queue_status | server call | read only | none | not possible: refusal `This Premiere build does not expose app.encoder.isRunning, and app.encoder exposes no other documented queue-status method, so the Adobe Media Encoder queue state cannot be read` | pr2_c6/rqs.jsonl |
| export_sequence_edl | server call, video track 0, 25 fps | CMX 3600 text, `FROM CLIP NAME` comments: 2 events (00:00:00:00-05:00, 05:00-15:00) matching the 2 clips | server only | readback of text | fn/v1.edl |
| export_as_fcp_xml | server call | xmeml version 4 file (19 KB), no translation dialog for this sequence | server only | readback: w6_seq.xml (19 KB, xmeml, 375 frames at 25 fps: V1 clipA 0-125, clipB 125-375; A1/A2 same) imported with import_fcp_xml (new_project) into w6_imp.prproj; get_full_sequence_info reads sequence W6Seq 15 s, V1 clipA 0-5 s (in 0-5), clipB 5-15 s (in 0-10), A1 same; identical to the source W6Seq read | fn/seq.xml, c6_export/w6_seq.xml, w6_imp.prproj, imp2.jsonl, src_info.txt |
| export_omf | server call, 48 kHz 16 bit encapsulated | OMF file 2.9 MB + `seq.omfLog.txt` | server only | not possible: Premiere cannot import OMF and no reader on this machine opens it (ffprobe on w6_seq.omf, auto and -f aiff: "Invalid data found when processing input"). Side check, own parser: 8 embedded AIFC chunks extracted, ffprobe reads 4 as pcm_s16be 48 kHz mono 5.042, 10.042, 5.042, 10.042 s (source clips + 1 frame), the other 4 are 74-byte headers; OMF region timings not read | c6_export/w6_seq.omf, omf_aifc/ |
| export_aaf | server call | nothing: CEP backend has no Sequence.exportAsAAF; needs the UXP bridge (`export_aaf_uxp`), not available here | none | not possible (this host) | s7.jsonl |
| export_as_project | server call | a gzip .prproj (12.7 KB) holding only the active sequence (project export) | server only | gzip valid; not opened | fn/seq_only.prproj |
| export_sequence_review_frames, export_sequence_clip_review_frames, export_sequence_marker_review_frames | review frames call failed ("Premiere did not write any review frames") and left the recovery flag; clip/marker variants then not run | N frames as PNG in a folder | none | not possible (failed on this host; not retried per the rules) | s7.jsonl |
| export_review_markers | not called (writes CSV/JSON from caller-supplied rows; no Premiere state) | CSV or JSON file | none | changes nothing in Premiere | |
| export_facility_metadata_table | not called (writes an ALE table from supplied rows) | ALE text file | none | changes nothing in Premiere | |
| delete_preview_files | server call, media_type all, on a base with no rendered previews | deletes preview/render cache files on disk (QE DOM) | none | changes nothing: project compare after save = save noise only. Returns `deleted: null` with accepted handoff (no cache inventory; the base had no previews, so deletion itself was not observed) | pr2_c6/dpf.jsonl |
| enqueue_after_effects_render | not called | would queue a render in After Effects | none | not possible: needs After Effects; the only instance belongs to the user | |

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

## Not done
- HEVC preset, ADBEVideoBitrateEncoding names, frame-rate override (try changing the sequence rate), PNG/TIFF bit depth and alpha, DNxHR other levels (ADBEVideoResolution), H.264 profile/level, the checksum function of ParamArbData, loudness cross-check.
- OMF, FCP XML and the project export were not opened or imported back. AAF needs the UXP bridge.
- Windows: the scheduled task `adobe_decode_ame` still exists (registered once, re-registered with -Force per run); delete it when the job is finished: `Unregister-ScheduledTask adobe_decode_ame -Confirm:$false`.

## Interchange exports (27 Nov 2026; sequence of 3 video + 4 audio clips with a gap, tests/c6_export/X_*)
| function | result | status |
|---|---|---|
| export_as_fcp_xml + import_fcp_xml (mode new_project) | X_seq.xml (xmeml 4, duration 675 frames, 25 fps) read with `c6_export_more.py xml-summary`: video clips 0-75, 325-375, 425-675 frames, tone on 75-325 (audio exploded to mono tracks 2,3). Imported into new project X_imp.prproj: same sequence id/name, clips at 0-3 s, 13-15 s, 17-27 s on V1/A1 and tone 3-13 s on A2, identical to the source project's readback | readback (clip count and timings equal) |
| export_omf | X_seq.omf 5.9 MB OMFI (Bento) with 8 encapsulated mono AIFC files (4 x 5.042 s, 4 x 10.042 s = source length + 1 frame) and omfLog (25 fps, ProTools offset 0). Premiere cannot import OMF | parsed only (`c6_export_more.py omf-summary`); region timings inside the OMF not decoded; not imported |
| export_aaf | CEP backend has no AAF export; no export_aaf_uxp tool on this server | not possible (this host) |
