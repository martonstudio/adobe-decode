from upd import update
UI = "not done: needs a look in the After Effects UI (left for the user)"
update({
"AVItem.useProxy": ("render", "run/ae2/a1/e9.py: with -RStemplate 'Current Settings' an item with a proxy and use_proxy True rendered the proxy (74, green, 150); the same item with use_proxy set to False rendered the original (255); with 'Best Settings' (no proxies) every item rendered the original"),
"AVItem.setProxy": ("render", "run/ae2/a1/e9.py: a 64x64 line PNG with set_proxy(seq_003.png, gray 75) rendered 74 with Current Settings, 255 with Best Settings"),
"AVItem.setProxyToNone": ("render", "run/ae2/a1/e9.py: set_proxy then set_proxy_to_none rendered the original lines (255) under Current Settings; use_proxy re-reads False"),
"AVItem.setProxyWithPlaceholder": ("render", "run/ae2/a1/e9.py: a placeholder proxy named PXY made the Current Settings render stop with 'File Not Found PXY', so After Effects read the proxy py_aep wrote (a placeholder cannot be shown in a render)"),
"AVItem.setProxyWithSequence": ("render", "run/ae2/a1/e9.py: set_proxy_with_sequence(seq_005.png) rendered gray 150 at frame 5 under Current Settings, the original (255) under Best Settings"),
"AVItem.setProxyWithSolid": ("render", "run/ae2/a1/e9.py: a green proxy solid rendered 0,254,0 under Current Settings, the original (255) under Best Settings"),
"Project.autoFixExpressions": ("render", "run/ae2/a1/e11.py: layer expressions with thisComp.layer(\"Gone\") and thisComp.layer('Gone') (no such layer) rendered the fallback 255; after auto_fix_expressions('Gone', 'Target') both rendered 102 = the 40 percent opacity of layer Target"),
"Project.consolidateFootage": ("render", "run/ae2/a1/e12.py: 3 imports of one PNG (one renamed) plus a second PNG: footage items 5 before, 3 after (returns 2); the saved file re-reads 3, its four layers point at the kept items and After Effects rendered them (255 and 62,0,0 pixels)"),
"Project.replaceFont": ("render", "run/ae2/a1/e10.py: a text layer set to ArialMT read style.font.length 7 (35 percent, 88) in After Effects; after replace_font('ArialMT', 'CourierNewPSMT') it read 14 (70 percent, 179); returns True"),
"Item.comment": (UI, "run/ae2/a1/e13.aep: aerender opened and rendered it and py_aep re-reads the comment 'hello' on a footage item and a comp; expressions source.comment and comp().comment error (fallback 255), so no expression reads it"),
"Item.label": (UI, "run/ae2/a1/e13.aep: aerender opened and rendered it and py_aep re-reads label 1 (red) on a footage item and a comp; expressions source.label and comp().label error (fallback 255)"),
"Item.addGuide": (UI, "run/ae2/a1/e13.aep: aerender opened and rendered it and py_aep re-reads Guide(horizontal, 10.0), Guide(vertical, 20.0), Guide(vertical, 30.0) on a comp and Guide(horizontal, 5.0) on a footage item; guides are not rendered and no expression reads them"),
"Item.removeGuide": (UI, "run/ae2/a1/e13b.py, e13_edit.aep: remove_guide(0) left two guides; aerender opened and rendered the saved file and py_aep re-reads them; guides are not rendered and no expression reads them"),
"Item.setGuide": (UI, "run/ae2/a1/e13b.py, e13_edit.aep: guide.position = 99.0 and guide.orientation_type = HORIZONTAL on an item's guides were saved, re-read (Guide(vertical, 99.0), Guide(horizontal, 30.0)) and rendered by aerender; guides are not rendered and no expression reads them", "`item.guides[i].position`, `.orientation_type` (set)"),
})
