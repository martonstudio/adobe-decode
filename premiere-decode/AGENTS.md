# Audio effect parameters in .prproj: decode and write rules

A .prproj is gzip-compressed XML. The tools are in `tools/` (see README.md). Most are read-only; `fxcodec.py`, `prproj_edit.py` and `prproj_fx.py` write a NEW file and never the input.

Naming used below: `decode2` ... `decode6` are the rounds of experiments the findings come from, each with its own test projects, scripts, renders and signal files. Those test projects and scripts are NOT included in this repository; statements that cite them (gate_A, P2, T5b, CAL1, S1, ...) are findings that cannot be re-run from here. `templates/fx_templates.prproj` (a project holding every effect once, defaults reset) and `templates/es_template.prproj` (a project holding an Enhance Speech component) are also not included; `fxcodec.py add`, `track-fx` and `enhance` need them (see Tools).

Verified in Premiere 26.5.3 (macOS) by writing a file with fxcodec.py, opening it through a Premiere MCP server (tools such as open_project and get_effect_properties; not part of this repository) and reading values back. decode2 was readback only; decode4 (see the last section) adds render proof through Adobe Media Encoder (white noise in, transfer function out) and unit curves.

## Hash rule (the gate)
- `<OpaqueData Encoding="base64" BinaryHash="FRONT12-LEN4">` is a content-addressed KEY into a store inside the file. ONE element per distinct hash carries the base64 data (carrier); every other use is an empty `<OpaqueData ... BinaryHash="same"/>` (reference). In the EQ reference project (every audio EQ effect once; not included): 54 carriers, 378 references, 48 hashes referenced, 0 references without carrier. Any regex on `>...</OpaqueData>` misses the empty references.
- Premiere does NOT check the hash against the content on load. Same hash + edited data: accepted (gate_D). It changes every component that references that hash.
- Random hash front + correct tail on a carrier that other components reference: "The project appears to be damaged" (gate_A). Cause: dangling references, not the hash value. Same for gate_E (decoded length changed, tail rewritten, old refs dangling).
- A new key works when the old data stays reachable (P2): new random front + tail = decoded length + 12 on the edited component's own carrier, old data moved to another user of the old hash. Opened; edited clip changed, neighbour clip unchanged. So H1 holds per component. fxcodec `mode='instance'` does this; `mode='shared'` edits the carrier in place (same length, all users change).
- Premiere on save writes a new key per changed blob (new front, tail = new length + 12) and dedupes identical blobs. The front is not md5/sha*/blake2/crc32 of the data (tried); not needed.

## Which store wins on load (readback)
- Param object has `<IsTimeVarying>false</IsTimeVarying>`: value comes from the BLOB; CurrentValue/StartKeyframe ignored (gate_B CV-only: no change; gate_D/E2 blob-only: changed).
- Param object has NO IsTimeVarying element (keyframe-capable: Hard Limiter Look-Ahead/Release, Dynamics Input Gain, DeEsser Attack/Release): value comes from CurrentValue/StartKeyframe; blob ignored (P4: blob-only unchanged, CV-only changed).
- Params with neither CV nor flag (Hard Limiter Link Channels, Decay to Ceiling): from the blob.
- Components without blob (Internal Highpass/Lowpass/Volume/Channel Volume): CurrentValue/StartKeyframe only (Highpass and Lowpass verified P3/P5).
- Safe rule: write both. fxcodec does.

## Blob formats
- XML plist (Graphic EQ 3792d46f, Parametric EQ 8edcd326, Dynamics f76dad9c, Hard Limiter e0b23f05): `<key>ParamList</key><array>` of float32 text, then Type, Version. ParamList[i] = Param Index i+1 (Index 0 = Bypass, no float). Floats are the NORMALISED values. Graphic EQ bands are clamped by Range: 0.5 +/- 0.1285 at Range 0.2911 (blob 0.8 reads back 0.6285).
- Binary (DeEsser ffbe710f, Vocal Enhancer 82882adc, Multiband Compressor 3981e750, DeNoise c6762838): 12-byte header (2 bytes type, ASCII `nafetS`, uint32 count) + float32 LE; float[i-1] = Param Index i. Floats are RAW UNITS (dB, ms, Hz, ratio). Out-of-range raw values are not clamped: readback goes outside 0-1 (20 Hz DeEsser centre = -0.0417).
- Highpass/Lowpass/Volume/Channel Volume: no blob.

## Units (linear: norm = (raw - lo)/(hi - lo)); table is fxcodec.UNITS
| effect | param | lo | hi | status |
|---|---|---|---|---|
| DeEsser | Threshold | -80 dB | 0 | verified (write raw, read norm) |
| DeEsser | Center Frequency | 500 Hz | 12000 | verified |
| DeEsser | Bandwidth | 100 Hz | 7500 | verified |
| DeEsser | Attack | 0.1 ms | 500 | verified at both ends (norm 0 -> 0.1, 1 -> 500 in Premiere-saved blobs) and file write -> readback (20 ms -> 0.03981) |
| DeEsser | Release | 10 ms | 500 | verified at both ends (0 -> 10, 1 -> 500) and file write -> readback (150 ms -> 0.2857) |
| Multiband Comp | Output Gain, Gain 1-4 | -18 dB | +18 | verified |
| Multiband Comp | Threshold 1-4 | -60 dB | 0 | verified |
| Multiband Comp | Ratio 1-4 | 1 | 30 | verified |
| Multiband Comp | Attack 1-4 | 0 ms | 500 | verified |
| Multiband Comp | Release 1-4 | 0 ms | 5000 | verified |
| Multiband Comp | Cutoff 1-3 | 20 Hz | 20000 | verified |
| DeNoise | Amount | 0 | 1 | verified (identity) |
| DeNoise | Make-Up Gain | 0 dB | 20 dB | RENDER: norm 0 -> 0.00 dB, 0.5 -> +10.00 dB (1.0 clipped in the test); blob holds the NORMALISED value, written by fxcodec as such |
- Not decodable from the file (blob holds normalised only, no raw twin): Graphic EQ, Parametric EQ, Dynamics, Hard Limiter, Highpass, Lowpass. The MCP does not show display units either (verified decode4: get_effect_properties/set_effect_property are normalised only, apart from Volume Level displayValue). Their curves were measured by rendering: see 'decode4' below (fxcodec.UNITS_FN).
- c6762838 is DeNoise (not DeReverb). e0b23f05 Hard Limiter; f76dad9c Dynamics Processing; 3792d46f Graphic Equalizer (10 Bands); 8edcd326 Parametric Equalizer; 3981e750 Multiband Compressor; ffbe710f DeEsser; 82882adc Vocal Enhancer (one Mode param).

## Param index per effect (Param Index = blob float index + 1 = CurrentValue object Index)
- Graphic EQ: 1 Accuracy, 2 Gain, 3 Range, 4 Reset, 5-14 EQ Band 1-10, 15 Is Processing.
- Hard Limiter: 1 Maximum Amplitude, 2 Input Boost, 3 Look-Ahead Time, 4 Release Time, 5 Link Channels, 6 Decay to Ceiling, 7 Limit True Peak.
- Dynamics (32 floats): 1-4 Level Detector Attack/Release, Gain Processor Attack/Release; 5 Lookahead Time; 6 Input Gain; 7 Output Gain; 8 Low Cutoff; 9 High Cutoff; 10 Lock Filter; 11 Number of X/Y Pairs; 12 Link Channels; 13 Peak/RMS; 14 Envelope Only; 15 Spline Curves; 16 Noise Gating; 17 Current Tab; 18-31 Location/Value 1-7; 32 Make-Up Gain.
- Parametric EQ (45 floats): 1 Low Shelf Frequency, 2 Low Shelf Gain, 3 High Shelf Frequency, 4 High Shelf Gain, 5-24 EQ Band 1-5 as (Center Frequency, Q, Gain, Enable), 25 Gain, 26 ConstantQ, 27-28 shelf orders, 29 Ultra-Quiet Mode, 30-31 shelf enables, 32 Original Sample Rate, 33-37 Bandwidth 1-5, 38-43 High-Pass/Low-Pass enable/cutoff/slope, 44 Bypass, 45 LowGraphRange.
- DeEsser (7 floats): 1 Threshold, 2 Attack, 3 Release, 4 Center Frequency, 5 Bandwidth, 6 Output Sibilance Only, 7 Mode.
- Multiband Compressor (104 floats): 1 Output Gain, 2-5 Threshold 1-4, 6-9 Ratio 1-4, 10-13 Attack 1-4, 14-17 Release 1-4, 18-21 Gain 1-4, 34-36 Cutoff 1-3, rest flags/meters.
- DeNoise: 1 Amount, 2 Make-Up Gain, 3 Auto Gain, 4 Shelve Type, 5 Output Difference Signal.
- Highpass / Lowpass: 1 Cutoff (CurrentValue only).

## What failed
- Editing only CurrentValue: no effect for params flagged IsTimeVarying=false.
- Hash front analysis (md5, sha1/2/3, blake2, crc32, with length-header variants): no match. Not needed; delegated to decode3.
- Changing decoded length with the hash string kept, or changing the hash at the carrier only: project refused as damaged.
- MCP: open_project blocks on the Link Media dialog (the EQ reference project had missing picture files); decode2/esc.sh sends Escape after N seconds. set_effect_property refuses params that report isTimeVarying true ("Keyframed parameters require a time-specific keyframe tool"). apply_audio_effect names that work: "Parametric Equalizer", "Multiband Compressor", "DeNoise", "Highpass", "Lowpass"; not "High Pass", "Low Pass", "Panner".

## Not done / unverified
- No render or playback check of any value.
- Parametric EQ: storage rule confirmed on a Premiere-saved file (MCP-set Band 3 Gain = blob float 14 and CV); file write -> readback not run. Vocal Enhancer not exercised. Multiband write via fxcodec (P5) not read back; the same raw->norm mapping was verified in P3 by hand-written blobs.
- Volume keyframes, track-level effects, Essential Sound tags, Panner: moved to decode3.


# decode4 (Premiere 26.5.3, 25 Nov 2026): render proof, Parametric EQ, units, CLI

Method: noise10.wav (white noise, 10 s, stereo 48 kHz) -> one 4 s clone of a clip per setting (fxcodec.clone_clip + add_effect), exported with Adobe Media Encoder (`decode4/ame_run.py PROJECT SEQ OUT.wav`, 11 s per run when AME starts cleanly), transfer function H(f) = Welch cross-spectrum of export vs source over the same samples (`decode4/cal_an.py`). Segment tables: decode4/CAL1.json, CAL2.json (+ .wav). Template project for add-effect: templates/fx_templates.prproj (every effect once, defaults reset).

## Render rules (verified)
| rule | proof |
|---|---|
| A blob edit under a NEW random key + own carrier (fxcodec default `mode='instance'`) is audible | T5b and all CAL1/CAL2 PEQ/GEQ/Limiter segments: PEQ band 3 -12 dB at 1 kHz renders -12.00 dB |
| A blob edit IN PLACE under the OLD key is audible if the decoded length (hash tail = length + 12) is unchanged (`mode='shared'`) | T5a: -12.00 dB, identical spectrum to T5b. The decode3 R5B case (1302 byte blob under a 300+12 key) failed because the tail no longer matched the length |
| CurrentValue-only edit of an effect that has a ParamList blob is inaudible | T5c: 0.00 dB. Same as decode3 R1 |
| Internal Highpass/Lowpass: a kept FactoryPreset `<OpaqueData>` (shared hash fccda34e-...138) makes the renderer ignore the Cutoff CurrentValue | CAL1: cutoffs 0.01..0.9 all rendered as the 0.25 default. Premiere's own save after a parameter edit has NO OpaqueData on these components; with the element removed (fxcodec does it) CAL2 cutoffs render as expected |
| A fresh effect (untouched in Premiere) stores `FactoryPreset (Default)` instead of a ParamList. fxcodec cannot turn that into values by itself; take the effect from templates/fx_templates.prproj (`add`), which has a full ParamList | decode2/decode4 |
| Premiere's default for new clips adds the effect at chain end; a new component needs a free Component/ID in the chain; each added effect gets its own carrier/hash | add-effect readback (P3_build) honoured for 10 effects |

## Parametric Equalizer 8edcd326 (45 floats, index = Param Index - 1)
| param | map (norm v -> display) | status |
|---|---|---|
| Low/High Shelf Frequency, EQ Band n Center Frequency, High-Pass / Low-Pass Cutoff | Hz = 20 + 23980 v (48 kHz project; defaults 40, 18000, 50/200/800/3200/12800 Hz) | RENDER-VERIFIED (peak at predicted Hz within one 6 Hz bin for v .01..0.8; HP -3 dB at 267/1225/4811 Hz; LP -3 dB at 7213/14405/21604) |
| Low/High Shelf Gain | dB = 96 (v - 0.5) (+-48 dB) | RENDER-VERIFIED (+-4.7 dB at v .55/.45, +28.6 at .8; shelf midpoint at the stated Hz) |
| EQ Band n Gain | dB = 96 (v - 0.5) | RENDER-VERIFIED: v 0.375 gave -12.00 dB at the centre (T5) |
| Gain (output) | dB = 144 v - 96 (default v 0.6667 = 0 dB) | RENDER-VERIFIED at v .4/.5/.6/.6667/.7 (-38.5/-24.0/-9.6/0/+4.8); above +18 dB the 16 bit test clipped |
| EQ Band n Q | normalised; Q = 5000 v (default 0.0002 = Q 1). The renderer uses THIS value | render: Q 0.001 half-gain width 826 Hz, 0.004 width 249 Hz at 1 kHz: effective width narrows with v but the absolute Q scale vs the UI is not pinned. UNVERIFIED for dB/Q display |
| EQ Band n Bandwidth | v = bandwidth Hz / 20000. Premiere's readback derives Q = (centre Hz / bandwidth) / 5000 from it and ignores the stored Q; the renderer ignores Bandwidth and uses Q | CAL2 bwonly (0.005 vs 0.3 identical render); P3 readback. Write both consistently (fxcodec examples: mk_p3.py) |
| Band / shelf / HP / LP Enable | 0 or 1 | readback verified (band 2 off, HP/LP on); render of Enable not run (HP/LP enable rendered in CAL1) |
| Low/High Shelf Filter Order | quantised: v < 0.5 reads back 0, v >= 0.5 reads back 1; 0.5 and 1.0 rendered identically (steeper shelf than 0) | readback + render |
| High/Low-Pass Slope | continuous in the file, behaviour non-monotonic: attenuation 1.06 octave above a 7.2 kHz LP: slope 0 -43.8 dB, 0.2 -18.4, 0.4 (default) -35.5, 0.6 -51.9, 1.0 -9.8 | render, unfitted |
| ConstantQ, Ultra-Quiet, Original Sample Rate (0.25 = 48k), LowGraphRange | stored, read back; no render test | readback only |
File write -> MCP readback (P3_build, units written via fxcodec): all 45 values read back as written (frequencies, gains, enables, bandwidth, slopes, orders, output gain); Q values read back derived from bandwidth, orders collapse to 0/1.

## Other effects
| effect / param | map | status |
|---|---|---|
| Hard Limiter Maximum Amplitude | dB = 100 v - 100 (v .5/.6/.7/.8/.9 -> -50/-40/-30/-20/-10 dB output peak) | RENDER-VERIFIED |
| Hard Limiter Input Boost | dB = 150 v - 100 (v .5/.6667/.7 -> -25.0/0/+5.0 dB) | RENDER-VERIFIED (matches decode3 offline fit) |
| Hard Limiter Look-Ahead, Release | none | unmeasured |
| Internal Highpass / Lowpass Cutoff | the -6 dB point is Hz = 20 + 23980 v^2 (+-5 % for HP .047..0.4, +-2 % for LP .25..0.9); HP -3 dB is about 1.24x that, LP -3 dB about 0.8x. HP: v .047 -> -3 dB at 82 Hz, .065 -> 141, .1 -> 313, .25 -> 1863, .4 -> 4696. 2nd order-like skirt | RENDER |
| Internal Channel Volume Left/Right..., Volume Level | linear amplitude, 0 dB = 0.17782794: dB = 20 log10(v / 0.17782794) (v 0.5 -> +8.98, 0.3557 -> +6.02, 0.01778 -> -20.01) | RENDER-VERIFIED (Channel Volume); the MCP's Level displayValue uses the same curve |
| Graphic EQ 3792d46f band | dB = 140 (v - 0.5), clamped to +-(Range * ~61 dB): Range .1 -> 6.6 dB, .2911 -> 18.0, .5 -> 29.9 (measured at 1 kHz, band 6) | RENDER, +-5 %; Range 1.0 not separable (34.6 dB seen, 1/3 octave smoothing) |
| DeNoise c6762838 Make-Up Gain | dB = 20 v | RENDER at 0 and 0.5 |
| DeReverb aeb0b5ea | same 5 params as DeNoise (Amount, Make-Up Gain, Auto Gain, Shelve Type, Output Difference Signal) | name verified by apply_audio_effect("DeReverb"); units not tested |
| Vocal Enhancer 82882adc | blob 20 bytes: u32 @12 = 1, u32 @16 = Mode = round(2 v); 3 modes (norm 0, 0.5, 1) | file write -> readback verified for 0.5; Premiere-saved blobs for 0 and 1; render not run |
| Multiband Compressor | all units of the decode2 table, written by fxcodec in P3_build: Output Gain, Thresholds, Ratios, Attacks, Releases, Gains, Cutoffs read back exactly | readback verified (this closes decode2 'P5 not read back') |
| DeEsser all five | written by fxcodec (units) in P3_build, read back exactly | readback verified |
| Dynamics Processing f76dad9c (the Essential Sound Dynamics) | render gave level jumps of +20 dB and a non-monotonic Input Gain response with the template curve: not interpretable | UNVERIFIED, no units |
| Dynamics 1eee85a7 (classic AutoGate/Compressor/Expander/Limiter, 60 byte headerless blob) | not touched | UNVERIFIED |
| Panner / track Balance | not touched | UNVERIFIED |

## Tools
- `python3 fxcodec.py list IN --clip ID [--units]`, `set IN OUT --clip ID --fx NAME --param NAME --value V [--units]`, `add IN OUT --clip ID --fx NAME [--set PARAM=VALUE ...] [--units] [--template T.prproj]`. NAME = peq geq dynamics dynproc limiter highpass lowpass channelvolume deesser multiband denoise dereverb vocalenhancer volume, or a FilterMatchName prefix. OUT must be a new file.
- Python: fxcodec.clone_clip(text, src_item, start_ticks, dur_ticks), add_effect(text, item, template_text, template_component_id, values, units, keep_hash), set_fx(..., units=True), to_norm / from_norm, UNITS (linear), UNITS_FN (curves).
- Limits: `add` copies from the template project only; a component's Component/ID is the next free number in the chain; Channel Volume added by file cannot be read by name through the MCP when the clip already has the default Channel Volume (get_effect_properties returns the first); it renders correctly.
- AME: after a successful run the next launch sometimes never runs the script. Kill AME (`pkill -f "Adobe Media Encoder"`), wait 10 s, retry (decode4/ame_run.py kills before launching).


# decode5 (Premiere 26.5.3, 26 Nov 2026): dynamics units, writes by file, CLI ops
Method as decode4 (decode5/h5.py harness: clones of a clip, stepped 1 kHz sine or burst signals, AME export via decode4/ame_run.py, numpy analysis). Run several renders with decode5/runall.sh (kills AME and waits 14 s between runs; a plain second ame_run right after the first often never starts). Status per row: RENDER = measured in an AME export; READBACK = file write, opened in Premiere, read through the MCP.

## Dynamics Processing f76dad9c (ParamList normalised floats; fxcodec UNITS_FN)
| param | map | status |
|---|---|---|
| Make-Up Gain | dB = 100 v (template default 0.45 = +45 dB!) | RENDER +10/+20/+30 dB at .1/.2/.3 |
| Output Gain | dB = 96 (v - 0.5) | RENDER |
| Input Gain | net gain dB = 192 (v - 0.5) with an identity curve | RENDER (-9.6/+9.6/+28.8 at .45/.55/.65) |
| Location n / Value n | transfer curve, both axes dB = 100 v - 100 (-100..0 dB); Number of X/Y Pairs = 7 v; points need ascending Location. Curve is piecewise linear (Spline Curves 0). Measured output sits about +1 dB above the ideal curve for a sine (level detector offset) | RENDER: flat curve v .3/.5/.7/.9 gives out -69/-49/-29/-9 dB; slope-0.5 and slope-1.4 segments fit |
| Peak/RMS | 0 = peak detector: output +2 dB higher than RMS (v 1) on a flat-curve sine | RENDER, sign convention not matched to the UI |
| Level Detector Attack / Release, Gain Processor Attack / Release | linear in v. Time for the transient to settle to 6 dB: LD attack 370 ms x v, LD release 325 ms x v, GP attack 163 ms x v, GP release 662 ms x v (1.5 dB settling: 554 / 824 / 285 / 1094 ms x v) | RENDER, burst -40 -> -10 -> -40 dB; the UI ms scale is not known |
| Lookahead, Low/High Cutoff, Lock Filter, Noise Gating, Envelope Only | not measured | UNVERIFIED |

## Classic Dynamics 1eee85a7 (60-byte headerless blob, RAW units, fxcodec.set_dyn_raw / CLI set/add --fx dynamics)
Layout: [0]=0x12; section flag byte then floats: AutoGate flag@4 thr@5 attack@9 release@13 hold@17; Compressor flag@21 thr@22 ratio@26 attack@30 release@34 makeup@38; Expander flag@42 thr@43 ratio@47; Limiter flag@51 thr@52 release@56. Premiere reads the params from the blob (READBACK 17 params, two settings). Norm (CurrentValue/MCP) = (raw - lo)/(hi - lo), fxcodec.DYN_NORM: thresholds -60..0 dB, attack 0.1..10 ms (AutoGate and Compressor), AutoGate release 50..500, hold 0.1..100, Compressor ratio 1..8, Release 10..500 (Compressor, Limiter), Makeup 0..24 dB, Expander ratio 1..8, flags 0/1 (READBACK).
RENDER: Compressor thr -40 ratio 4 / 8 -> gain -5.9 / -6.8 dB at input -32 (ideal -6 / -7), makeup 12 -> +12.0 dB; Expander thr -40 ratio 3 -> -16.4 dB at -48 (ideal -16); AutoGate thr -40 / -30 closes at -40 / -32 peak input and opens one 8 dB step higher; Limiter thr -20 / -30 -> output peak -20 / -30. Attack/release/hold time behaviour UNMEASURED (only their norm range).

## Other effects
| effect | result | status |
|---|---|---|
| Hard Limiter Release Time | recovery of 12 dB reduction to within 1.5 dB: 52/102/154/256 ms at v 0/.25/.5/1 | RENDER |
| Hard Limiter Look-Ahead | gain reduction starts 5/8/12/19 ms before the level step at v 0/.25/.5/1 | RENDER (+-2 ms) |
| DeEsser (written by file) | audible: noise -13 to -18 dB at the 6 kHz centre, -6 dB at 3-5 kHz, -5 dB at 7-10 kHz for Center 6000 / Bandwidth 4000; Threshold -80 and -40 differ little on loud noise | RENDER |
| Vocal Enhancer Mode 0 / 0.5 / 1 (by file) | broadband +5 / +3..5 (low cut) / -5 dB tilt on noise: modes audibly differ | RENDER, mode names unknown |
| Multiband Compressor (by file) | thr -40 ratio 10 -> -10 to -21 dB falling with frequency; Gain 2 = +12 dB lifts 100 Hz..3 kHz by 8..12 dB | RENDER |
| DeNoise c6762838 Amount (zero noise profile, white noise) | broadband -15.3 dB at 0.5, -40 dB at 1.0 | RENDER |
| DeReverb aeb0b5ea Amount (same test) | -7.5 dB at 0.5, -15 dB at 1.0, high band less (-4 / -8 dB above 10 kHz) | RENDER; behaviour on real speech not tested |
| Essential Sound 7f446972 / 9d9d83e3, GEQ more points, Clip Panner | done in decode6 (below) | see decode6; PEQ Q / HP-LP slope UI scales stay UNVERIFIED |
| Track Balance | AudioTrack/Panner Balance 0..1: 0 = hard left (R silent), 1 = hard right, 0.25 -> R -3.02 dB (equal-power, R gain = sin(pi b) for b <= 0.5) | RENDER; fxcodec.set_track_balance, no CLI op |
| Clip-level Panner | not touched | UNVERIFIED |

## Writes by file (all in fxcodec.py; CLI ops level, keys, fader, track-fx, chanmap, strip run check_refs and refuse to write on a dangling ref)
| op | rule | status |
|---|---|---|
| Clip Level (`level --db`) | Internal Volume Stereo component (Component ID 1, Intrinsic true) at chain Index 0; Level linear, 0 dB = 0.17782794 x 10^(dB/20). The chain's `<DefaultVol>`, `<DefaultVolumeComponentID>`, `<DefaultChannelVolumeComponentID>` MUST be removed when an explicit Volume is added, otherwise Premiere also synthesises its own Volume + Channel Volume and the clip shows two Volumes (the MCP then reads the synthesised 0 dB one) | RENDER -12.0 / +6.0 dB; READBACK Level displayValue -12 dB, one Volume |
| Level keyframes (`keys --key SEC:DB`) | `<Keyframes>` on the Level param (format_keys, linear slopes as Premiere writes). Time = seconds in clip. Between two keys Premiere's curve is NEITHER linear amplitude NOR linear dB (mid of 0 -> -20 dB is -7.5 dB, ~ linear in amp^0.45). Use `--dense 0.05` to insert a key every 50 ms: ramps become straight in dB (-5/-10/-15 dB at 25/50/75 percent, exact) | RENDER; READBACK 4 keys with exact ticks, get_value_at_time 1.5 s = -7.53 dB (= the render) and -10.00 dB with --dense |
| Track fader (`fader --track N --db`) | AudioFader `Volume` param on the track chain: StartKeyframe + CurrentValue = linear amplitude 10^(dB/20) (unity 1.0, bound 5.623) | RENDER -12.01 / +6.00 / -6.00 dB (the last in C6 together with other ops) |
| Track effect (`track-fx --track N --fx highpass --set Cutoff=0.25`) | add_effect with chain_id of the track and front=True: component goes before fader and meter, Component ID 3, no Intrinsic | RENDER: track Highpass 0.25 transfer function identical to the same effect on the clip (-3.4 dB at 1.8 kHz); C6 opened in Premiere |
| Channel mapping (`chanmap --clip ID --channel K`) | clip of a recorder WAV (N mono channel AudioClips in the MasterClip): per-use AudioClip Source + MarkerOwner/Markers := master Clips[K], its SecondaryContent/Content := that Source, SecondaryIndex = K (omitted for 0), SubClip/OrigChGrp = K. Fixture made by Premiere (4-ch WAV import) | RENDER: A1 500 -> 4000 Hz, A4 4000 -> 500, A2 1000 -> 2000 (1 kHz absent, 2 kHz +6 dB); MC2 opened in Premiere. ChannelMapData (side-chain InputMapping) is a different thing and was not touched |
| Strip (`strip --clip ID`) | removes every non-intrinsic component and its params, hands each OpaqueData/ChannelMapData carrier to a surviving user of the same hash, renumbers chain Index, deletes ESP.*, MZ.EssentialSound.*, MZ.AudioCategorization.* from the item properties (`--keep-tags` keeps them) | RENDER: stripped clip 0.00 dB where the unstripped twin gave -38.5; open + save in Premiere + re-parse: stripped clip still 0 components and 0 tags, twin unchanged. A job project (already stripped, tags kept; not included) opened and saved: 153 clips, no component came back, 153 tags kept; so stale tags are harmless but removing them is clean |
| Survival of fader, track effect, balance, keys, chanmap, added effects through a Premiere open + save | decode6 item 1 | VERIFIED (below) |

Test projects and renders: decode5/R1..R10, P0/P25/P100, MC/MC2, C0..C6 (.prproj, .json = segment table, .wav = AME export). Fixtures: decode5/multi4.wav (4-ch tones), sine20.wav, stairA/C.wav, burstB.wav.


# decode6 (Premiere 26.5.3, 26 Nov 2026): survival, Enhance Speech, GEQ, track balance CLI
Harness: decode6/h6.py (decode5 harness, base project swapped to decode6 signal files), decode6/runall6.sh (AME renders), decode6/snap.py (dump every clip effect value, track chain value, balance and keyframe count of a .prproj as JSON).

## 1. Survival through Premiere open + save (VERIFIED)
S1.prproj (written by fxcodec): clip A = Level keys (dense, 13 keys) + Parametric EQ (band 3 1 kHz -12 dB) + Hard Limiter -20 dB; clip B = Level -6 + Highpass 0.1 + Dynamics Processing make-up 0.2; track A3 fader -6 dB + track Highpass 0.25 + Balance 0.25. Opened through the MCP, `save_project` (file rewritten), re-parsed: every effect value (blob and CurrentValue), the fader (0.50118720 vs 0.50118723 = float32 rounding), track Highpass, Balance and the 13 Level keys (same to float32) are intact. Premiere renumbers ObjectIDs (clips 432/438 became 88/89) and moves nothing else. MC2s.prproj (chanmap A1 4 / A2 3 / A3 3 / A4 1 from decode5) opened + saved: OrigChGrp and SecondaryIndex per clip unchanged.
RENDER: the Premiere-saved S1.prproj and the fresh fxcodec file S1_orig.prproj export bit-identical WAVs (max sample difference 0.0 on both clips, both channels). So a Premiere save keeps everything fxcodec writes, and the renderer treats both the same. Balance 0.25 shows as R -3 dB on clip A and B.

## 2. Essential Sound: Enhance Speech 7f446972 and 9d9d83e3 (decoded from a real Premiere-written component, render-verified)
- Real components existed in a job project (14 stale ones, written by Premiere; project not included). No UI or script was needed: the MCP has no Essential Sound tool and `execute_extendscript` is off (unsafe-script authority, not enabled).
- 7f446972 = **Enhance Speech**, CustomDisplayName "Enhance Speech", `<Intrinsic>true</Intrinsic>` (!), EssentialSound.EffectOrder -1, ChannelConfigData in = [Original Audio, Enhanced]. One param: `Mix Amount` (blob ParamList [mix], normalised 0..1, UnitsString %, 1.0 = 100 percent; clips of the job project had 0.07). Chain position Index 0 of the clip chain, followed by the Dialogue repair set (DeNoise@20, DeEsser@47, Vocal Enhancer@50, GEQ@45, Dynamics Processing f76dad9c@40, Hard Limiter@100 = EssentialSound.EffectOrder).
- 9d9d83e3 = the Enhance Speech MODEL component (params Model 0, Number of models 0.004008 = 1/249.5, blob ParamList [0, 0.0040080161]). It does NOT sit in the clip chain: it sits in a second chain referenced by the track item as `<PreRenderComponentChain ObjectRef>`; the item also has `<PreRenderMix ObjectRef>` (= the 7f446972 component of the clip chain) and `<PreRenderSourceItem ObjectRef>` (an AudioPreviewItem: Start, End, FilePath of a `.cfa` cache under "Adobe Premiere Pro Audio Previews", PreviewID). These three elements follow `PreRenderComponentChainHashVersion` in the item.
- RENDER (ES2, speech excerpt of an interview recording, AME export, 44 s the first time = the model runs inside the export): Mix 1.0 gives the enhanced speech (noise floor -39 -> -68 dB, level -21.2 -> -26.8 dB, band energy 20-200 Hz -6, 200-1000 -5, 1-4 k -6, 4-12 k -11 dB re the original); Mix 0.5 = 0.500 x original + 0.500 x Mix-1.0 signal (least squares), i.e. a LINEAR crossfade, norm mix = percent / 100 (VERIFIED). Mix 0 = original, bit-identical.
- Without the pre-render stage the Enhanced input is SILENT (ES1): output = (1 - mix) x original (mix 0.5 -6.02 dB, 0.07 -0.63 dB, 1.0 digital silence). So the component alone is a trap: always write all three elements. `fxcodec.py enhance IN OUT --clip ID --mix M` does (add_enhance_speech, template templates/es_template.prproj); the CLI-built clip rendered -26.4 dB at 0.5 like the hand-built one (ES4).
- Open + MCP readback: ES2 opens, the two clips list "Enhance Speech", `Mix Amount` reads 1 (norm). Not checked: the Essential Sound panel's own display (Dialogue tag + Enhance Speech slider) for a file-written clip.
- STRIP removes it (RENDER): the old strip kept Enhance Speech because it is marked Intrinsic and left PreRenderMix dangling. Fixed: only components with a match name starting `Internal` are kept; PreRenderComponentChain / PreRenderMix / PreRenderSourceItem and their objects are deleted. Stripped clips render bit-identical to the untouched reference (max sample difference 0.0 at mix 1.0 and 0.5), 0 occurrences of 7f446972 / 9d9d83e3 / PreRender refs left, check_refs clean.

## 3. UI display scales: PEQ Q, HP/LP slope, dynamics ms (UNVERIFIED)
The Effect Controls panel can be shown (MCP `set_workspace Effects` + `select_clips_in_range`; screencapture -x works) but the Parametric EQ and Dynamics Processing parameters sit under a collapsed "Individual Parameters" group (the "Edit..." custom setup opens a separate window). Expanding it needs a click in Premiere's window, which this agent does not do. Nothing in the file or the MCP gives the displayed number. Constraint: do not fit Q or ms to the UI until someone expands the group once and reads values for a clip written with known norm values (decode6/S1-style test file); until then use norm values with the render-measured effective behaviour of decode4/decode5.

## 4. Graphic EQ 3792d46f (more points, RENDER; G1.prproj / G1.json / G1.wav, noise 4 s per setting, 1/3 octave band energy re source)
- Band 6 (1 kHz), Range 0.5: v .30 / .40 / .45 / .48 / .52 / .55 / .60 / .70 / .80 -> -23.6 / -13.2 / -6.7 / -2.7 / +2.7 / +6.9 / +13.8 / +27.7 / +29.7 dB. dB = 140 (v - 0.5) holds within 1 dB for |dB| < 15 (gain slightly low: x0.98 positive, x0.96 at -7, x0.94 at -14, x0.84 at -28), then clamps.
- Clamp vs Range at v 0.8 (would be +42 dB): Range .05 / .15 / .25 / .35 / .70 / 1.0 -> +3.6 / +9.5 / +15.4 / +21.3 / +34.3 / +34.3 dB: max boost = 58.9 x Range + 0.7 dB up to a hard cap of +34.3 dB (reached at Range ~0.57). The earlier "Range 1.0 not separable" is this cap. Negative side clamps lower in magnitude (-23.6 at Range 0.5, v 0.3).
- All ten bands at +10 dB (v = 0.5 + 10/140), Range 0.5, one band at a time: own-band gain +7.9 / +8.0 / +8.7 / +9.6 / +9.8 / +9.9 / +9.9 / +9.9 / +9.9 / +9.9 dB (bands 31.25 62.5 125 250 500 1k 2k 4k 8k 16k; bands 1-3 read low because of the neighbouring-bin overlap); neighbours at +-1 band get 0.2-4 dB (skirt). A Range other than the template default (0.2911) also lifts the 31 Hz bin by +5.4 and 62 Hz by +2.4 dB regardless of the band set (flat default: 0.0). Use Range 0.2911 (default) when the low end must stay clean.
- File write -> readback of GEQ values: decode2/decode4 (clamp by Range). Flat default renders 0.0 dB.

## 5. Panner / Balance
- Track Balance: `fxcodec.py balance IN OUT --track N --pan -100..100` (or `--value 0..1`; 0.5 centre; pan p -> 0.5 + p/200). Render-verified (decode5: 0.25 -> R -3.02 dB) and survived Premiere open + save (item 1: Balance 0.25 identical, R -3 dB in the render of the saved copy). `--track` is the `0 = first track with that Index in the file` integer, or `uid:<first characters of the AudioClipTrack ObjectUID>` to pick the track of ONE sequence (an integer matches the first sequence with such a track: the job project had 5 sequences).
- Clip Panner: UNVERIFIED, not writable. The job project and the test projects contained only track panners (StereoToStereoPanProcessor / DefaultPanProcessor under `AudioTrack/Panner`, param Balance, no Intrinsic chain component), no clip-level panner of any kind; the MCP `set_clip_pan` refuses ("no writable Balance or Pan property") on a stereo clip. Without a Premiere-written reference there is nothing to copy. Constraint: get one by panning one clip once in Premiere (Effect Controls > Panner), save, diff the track item; do not guess ClassIDs.

## 6. Other findings
- `track_chain` / `--track N` were sequence-agnostic; `uid:` form added (see 5).
- The job project's clips carried BOTH `<DefaultVol>true` (Premiere synthesises Volume + Channel Volume, read by the MCP at Index 0/1) AND their own explicit `Internal Volume` component (mono type, Component ID 4, plus Internal Channel Volume ID 3). `level` / `keys` edit the existing explicit component, so a clip then shows two Volumes in Premiere (default 0 dB + the explicit level): the level applies once. `strip` removes the explicit Channel Volume (not marked Intrinsic) but keeps the explicit Volume.
- Example mix on a copy of a job project: see 'Building a mix by file' below; the result loaded in Premiere and read back Level -3 dB, PEQ band 3 centre 3000 Hz / +3 dB, limiter -1 dB (sample project not included).
- Killing AME (pkill) after each export leaves macOS "Adobe Media Encoder quit unexpectedly" dialogs on screen; harmless.


# Building a mix by file (fxcodec CLI)

`tools/fxcodec.py` edits a Premiere project as a file: no Premiere window, no MCP. Every command reads one .prproj and writes a NEW one (OUT must not be IN), checks that every reference still resolves, and refuses to write if not. Never run it on your own project in place: copy first. Details and measurements are in the sections above.

Run: `python3 tools/fxcodec.py <command> IN.prproj OUT.prproj ...`

## Finding the ids
- `--clip` = ObjectID of an `AudioClipTrackItem` (a clip on the timeline). `--track` = a number (the FIRST track in the file with that Index, 0 = A1; wrong when the file has several sequences) or `uid:<first characters of the track's ObjectUID>` (one track of one sequence).
- `python3 tools/prproj_edit.py list IN.prproj` prints sequences, tracks and clip ObjectIDs. To list track ObjectUIDs and the clip ids on each track, a few lines of Python (prints only ids):
```
import sys; sys.path.insert(0,'tools'); import fxcodec as fx, re
t = fx.load('project.prproj')
for m in re.finditer(r'\n\t<AudioClipTrack ObjectUID="([^"]+)".*?\n\t</AudioClipTrack>', t, re.S):
    ids = re.findall(r'<TrackItem Index="\d+" ObjectRef="(\d+)"/>', m.group(0)); print(m.group(1)[:8], ids[:5])
```
- `python3 tools/fxcodec.py list IN --clip ID --units` shows a clip's effects and values (norm, and display units where known).

## Worked example (runs on a COPY of a project; CLIP_D = a dialogue clip id, CLIP_M = a music clip id, TRACK_D / TRACK_M = `uid:<first characters>` of their tracks)
```
fxcodec.py strip     s0 s1 --clip CLIP_D                                   # remove all effects (and Essential Sound tags); Volume stays
fxcodec.py chanmap   s1 s2 --clip CLIP_D --channel 1                       # use channel 2 (0-based 1) of a 5-channel recorder WAV
fxcodec.py level     s2 s3 --clip CLIP_D --db -3                           # clip Volume Level -3 dB
fxcodec.py track-fx  s3 s4 --track TRACK_D --fx highpass --set Cutoff=0.065   # track Highpass, about 130 Hz
fxcodec.py add       s4 s5 --clip CLIP_D --fx peq --units --set 'EQ Band 3 Center Frequency=3000' --set 'EQ Band 3 Gain=3'
fxcodec.py add       s5 s6 --clip CLIP_D --fx limiter --units --set 'Maximum Amplitude=-1'
fxcodec.py keys      s6 s7 --clip CLIP_M --key 0:0 --key 2:-12 --key 6:-12 --key 8:0 --dense 0.05   # music ducking: down 12 dB between 2 s and 6 s
fxcodec.py fader     s7 out --track TRACK_M --db -2                 # music track fader -2 dB
```
Notes: `--units` means values are Hz / dB / ms (where the table below says so); without it values are Premiere's normalised 0..1. `add` and `set` do not run the reference check; run it with `python3 -c "import fxcodec as fx; print(fx.check_refs(fx.load('out.prproj')))"` from `tools/` (expect 0 and 0). In the project used for this example the dialogue track already had a Highpass (0.082), so `track-fx` adds a second one; its clips kept their own explicit Volume next to Premiere's default one, so Premiere shows two Volumes on such a clip and the level applies once.
Result of the example in Premiere (verified; the example project is not included): the file opens (active sequence loads), the dialogue clip reads Level -3 dB, PEQ band 3 centre 3000 Hz and +3 dB, Hard Limiter -1 dB. Not read back or rendered for that file: chanmap, track Highpass, the keys and the fader (each is verified separately, see the table).

## Function table
Verified = file write, then opened in Premiere (MCP readback) and/or rendered through Media Encoder and measured. "Survives save" = still intact after Premiere opened and saved the project (decode6).

| Function | Command | Status |
|---|---|---|
| Clip Level (dB) | `level --db` | verified: render -12 / +6 dB, readback; survives save |
| Level keyframes / ducking | `keys --key SEC:DB [--dense 0.05]` | verified: render, readback (exact ticks); survives save. Use `--dense` for dB-straight ramps |
| Track fader | `fader --track --db` | verified: render -12 / +6 dB; survives save |
| Track effect | `track-fx --track --fx --set` | verified: render identical to the same effect on a clip; survives save |
| Track balance | `balance --track --pan -100..100` | verified: render (0.25 = R -3 dB); survives save |
| Clip Panner | none | unverified: Premiere has no clip-panner record to copy; the MCP cannot set one |
| Channel map (recorder WAV channel) | `chanmap --clip --channel K` | verified: render (tones swap), opened in Premiere, survives save |
| Strip effects | `strip --clip [--keep-tags]` | verified: render 0.00 dB; also removes Enhance Speech and its pre-render stage (render bit-identical to reference) |
| Add / set effect | `add`, `set` | verified for the effects below; `--units` per table |
| Parametric EQ: frequencies, gains, output gain | Hz = 20 + 23980 v, dB = 96 (v - 0.5), out dB = 144 v - 96 | verified: render + readback |
| Parametric EQ: Q | norm; Q = 5000 v is the renderer's value | unverified for the on-screen Q (panel group not expanded) |
| Parametric EQ: HP/LP slope | norm, behaviour non-monotonic | unverified (no fit, no UI scale) |
| Graphic EQ | dB = 140 (v - 0.5), clamp 58.9 x Range + 0.7 dB, cap +34.3 | verified: render, 26 settings (decode6 section 4) |
| Hard Limiter: ceiling, input boost, look-ahead, release | dB = 100 v - 100; 150 v - 100; ms see decode5 | verified: render |
| Internal Highpass / Lowpass | -6 dB Hz = 20 + 23980 v^2 | verified: render (needs the FactoryPreset blob removed, fxcodec does) |
| Channel Volume | dB = 20 log10(v / 0.17782794) | verified: render |
| Dynamics Processing (ES dynamics) | curve axes dB = 100 v - 100, gains, makeup | verified: render (times in v only; ms scale unverified) |
| Classic Dynamics 1eee85a7 | raw units (dB, ms, ratio) | verified: render thresholds / ratio / makeup; attack, release, hold times unmeasured |
| DeEsser, Multiband Compressor | raw units | verified: readback (units), render (audible, not fitted) |
| DeNoise, DeReverb | amount, makeup dB = 20 v | verified: render |
| Vocal Enhancer | Mode 0 / 0.5 / 1 | verified: readback + render; mode names unknown |
| Enhance Speech | `enhance --clip --mix 0..1` | verified: render (linear crossfade, noise floor -39 to -68 dB at 1.0), opens in Premiere, readback Mix Amount; the Essential Sound panel view of a file-written clip not checked |
| Essential Sound tags (Dialogue etc.) | stripped only | writing a new Dialogue tag by file: unverified |
| Survival of everything above through open + save | decode6 item 1 | verified (Level keys, PEQ, Limiter, Highpass, DynProc, fader, track Highpass, balance, chanmap) |
| UI display of Q, slopes, ms | none | unverified |

## Rules
- Always render to judge sound: values the MCP shows are normalised. Premiere renders in AME from the shell (the decode4 / decode6 harness scripts, not included); kill AME afterwards.
- A project written by file is only accepted if every reference resolves (the tool checks) and hash carriers are kept (the tool handles it). A clip written with Enhance Speech needs its pre-render stage (the `enhance` command writes it).
- Open the result through the MCP (`open_project`) and read one clip back before trusting a long chain.

## Reading and inspection tools (no verification claims)
`dump.py`, `index.py`, `tree.py`, `walk.py` and `refcheck.py` read a DECOMPRESSED .prproj (`gzip -dc project.prproj > project.xml`); `refcheck2.py` and `clip_media.py` read the .prproj directly. `prproj_edit.py` (move, trim, add and remove Constant Power fades, list, check) works on object text and keeps everything it does not touch byte-identical. The ten tools were copied for this repository without being re-run on a project; the verification markers above come from the original experiments. `prproj_fx.py` (add an effect cut from a template; its `cut` subcommand builds the template) has no verification claim of its own; `fxcodec.py` covers the same ground with verified results.
