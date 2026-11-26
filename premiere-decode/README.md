# premiere-decode

Tools and format notes for reading and editing Adobe Premiere Pro `.prproj` files (gzip-compressed XML) without the GUI.
`AGENTS.md` is the technical reference: hash/blob rules, parameter units, what was verified in Premiere 26.5.3 and what was not.
`coverage.md` lists every Premiere function with the file operation that reproduces it and how far it was proven (rendered, read back by Premiere, unverified, not possible). `file_format.md` describes the objects and fields behind them. Both are built from `areas/*.md` by `tools/build_docs.py`; one tool per area sits in `tools/` (`c1_ingest.py`, `c2a_sequences_tracks.py`, `c2b_cut_editing.py`, `c5_audio.py`, `c6_export.py`, `c7_graphics_captions.py`, `c8_markers_metadata.py`, `c9_video_effects.py`). Several of them need a Premiere-made seed or template project (effects seed, audio effect template, title donors) that is not in this repository yet.
Python 3, standard library only. All tools are in `tools/`; editing tools write a NEW file and refuse to overwrite the input.
- `fxcodec.py`: read and write audio-effect values, clip Level and keyframes, track fader/effects/balance, channel map, strip effects, Enhance Speech. `python3 tools/fxcodec.py list|set|add|level|keys|fader|track-fx|balance|enhance|chanmap|strip IN.prproj [OUT.prproj] ...` (`add`, `track-fx`, `enhance` need template projects that are not included; pass `--template`).
- `prproj_edit.py`: list sequences, tracks and clips; move or trim a clip; add or remove audio fades; self-check an output. `python3 tools/prproj_edit.py list|move|trim|fade-add|fade-remove|check IN [OUT] ...`
- `prproj_fx.py`: add an effect cut from a Premiere-saved project to clips, driven by a JSON plan. `python3 tools/prproj_fx.py IN OUT --plan plan.json`; `python3 tools/prproj_fx.py cut SRC FILTER_MATCH_NAME NAME` builds a template.
- `prproj_compare.py`: what changed between two saves, object by object, immune to Premiere's ObjectID renumbering. `python3 tools/prproj_compare.py BEFORE.prproj AFTER.prproj [--ignore-view] [--class NAME] [--full]`
- `ppro_mcp.py`: call the premiere-pro-mcp server from the shell to make Premiere do something and save (reference projects for `prproj_compare.py`); needs Premiere open with that server's connector panel. `python3 tools/ppro_mcp.py tools OUT.json | call TOOL '{...}' | run STEPS.json`
- `refcheck2.py`: count objects, duplicate ids, dangling references and hashes without a carrier. `python3 tools/refcheck2.py IN.prproj`
- `refcheck.py`: dangling-reference count on a decompressed XML file. `python3 tools/refcheck.py IN.xml`
- `index.py`: object counts by tag and the list of sequences (decompressed XML). `python3 tools/index.py IN.xml`
- `walk.py`: the smallest sequences by reachable-object count (decompressed XML). `python3 tools/walk.py IN.xml`
- `tree.py`: reference tree below a sequence, limited fan-out. `python3 tools/tree.py IN.xml SEQUENCE_UID FANOUT`
- `dump.py`: save a sequence and the objects around it to XML files for reading. `python3 tools/dump.py IN.xml SEQUENCE_UID OUT_DIR` (OUT_DIR must exist)
- `clip_media.py`: media file path reached from object ids. `python3 tools/clip_media.py IN.prproj ID [ID...]`
Decompress for the XML tools with `gzip -dc project.prproj > project.xml`. Always work on a copy of a project.
