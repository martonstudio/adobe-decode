# c6_export: export, presets, Media Encoder

## Export recipe for other agents
One command (Mac side, from any folder; Premiere on Windows; verified 26 Nov 2026, Premiere 26.5.3):

    python3 ROOT/premiere-decode/tools/c6_export.py render 'C:\adobe_decode\<area>\X.prproj' OUT.mp4 h264 --local LOCALDIR [--seq "Sequence name"]

- It runs `open_project` (X.prproj, its active sequence; `--seq` calls set_active_sequence), then `export_sequence` (blocks until done, 15 s of 720p H.264 takes a few seconds), then copies `OUT.mp4` from the project's Windows folder to LOCALDIR with scp. Prints the local path. Needs no `source win_env.sh` (the tool reads it).
- Short preset names: `h264` (Match Source High bitrate), `h264_med`, `hevc`, `prores` (422), `prores_hq`, `dnxhr` (SQ 2K 25), `wav` (48 kHz 16 bit), `aiff`, `png`/`tiff`/`jpeg` (sequence). The extension of OUT must fit the preset: .mp4, .mov (prores), .mxf (dnxhr), .wav, .aif, .png/.tif/.jpg. Or pass any .epr: a Windows path, or a LOCAL .epr file (copied next to the project).
- System presets live in `C:\Program Files\Adobe\Adobe Premiere Pro 2026\MediaIO\systempresets\<FourCC_FourCC>\<name>.epr` (537 files; same set under Media Encoder 2026). `get_encoder_presets` lists them with paths.
- The raw MCP route is the same two calls: `open_project {"path":...}` then `export_sequence {"output_path":..., "preset_path":..., "overwrite":true}` (needs `expected` nothing). `export_sequence` reports `verified:false / committed_unverified` when ffprobe cannot be reached from the Windows side: that is normal, the file is written; ffprobe it on the Mac.
- Trap: another agent's failed call leaves `HOST_RECOVERY_REQUIRED` and every write then refuses. `render` handles it (inspect_operation_recovery backend cep + acknowledge_operation_recovery, both inside ONE server session, because the host-state revision changes every few seconds while other agents work; two separate calls give HOST_STALE_RECOVERY).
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
