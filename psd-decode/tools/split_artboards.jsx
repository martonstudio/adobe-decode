// Split every artboard of a PSD into its own layered PSD + flattened PNG (the reference frame).
// The one Photoshop step of PSD prep (psd-tools cannot write smart objects). Edit SRC and OUT, then:
//   osascript -e 'tell application "Adobe Photoshop (Beta)" to do javascript file (POSIX file "/path/split_artboards.jsx")'
// Output: OUT/PSD/<prefix>_<artboard>.psd and OUT/PNG/<prefix>_<artboard>.png. Hidden layers inside artboards are kept;
// layers outside artboards are dropped. Crop uses Photoshop's own artboardRect: psd-tools coordinates have a
// different origin in artboard documents, so rects taken from psd-tools crop the wrong area.
#target photoshop
var SRC = File("~/Downloads/INPUT.psd");          // edit
var OUT = "~/Desktop/ARTBOARDS/";                  // edit (PSD/ and PNG/ must exist)
var PREFIX = "JOB";                                // edit
app.displayDialogs = DialogModes.NO;

function artboardRect(doc, layer) {
  doc.activeLayer = layer;
  var r = new ActionReference();
  r.putEnumerated(charIDToTypeID("Lyr "), charIDToTypeID("Ordn"), charIDToTypeID("Trgt"));
  var d = executeActionGet(r);
  if (!d.hasKey(stringIDToTypeID("artboardEnabled")) || !d.getBoolean(stringIDToTypeID("artboardEnabled"))) return null;
  var ab = d.getObjectValue(stringIDToTypeID("artboard")).getObjectValue(stringIDToTypeID("artboardRect"));
  return [ab.getDouble(stringIDToTypeID("left")), ab.getDouble(stringIDToTypeID("top")),
          ab.getDouble(stringIDToTypeID("right")), ab.getDouble(stringIDToTypeID("bottom"))];
}

var src = app.open(SRC), names = [], log = [];
for (var i = 0; i < src.layers.length; i++) if (artboardRect(src, src.layers[i])) names.push(src.layers[i].name);
for (var b = 0; b < names.length; b++) {
  app.activeDocument = src;
  var d = src.duplicate(names[b], false);
  for (var i = d.layers.length - 1; i >= 0; i--) if (d.layers[i].name != names[b]) { d.layers[i].allLocked = false; d.layers[i].remove(); }
  var R = artboardRect(d, d.layers[0]);
  var u = new ActionDescriptor(), ref = new ActionReference();
  ref.putEnumerated(charIDToTypeID("Lyr "), charIDToTypeID("Ordn"), charIDToTypeID("Trgt"));
  u.putReference(charIDToTypeID("null"), ref);
  executeAction(stringIDToTypeID("ungroupLayersEvent"), u, DialogModes.NO);
  d.crop([UnitValue(R[0], "px"), UnitValue(R[1], "px"), UnitValue(R[2], "px"), UnitValue(R[3], "px")]);
  var nm = PREFIX + "_" + names[b].replace(/[^A-Za-z0-9_-]+/g, "_");
  var po = new PhotoshopSaveOptions(); po.layers = true; po.embedColorProfile = true; po.maximizeCompatibility = true;
  d.saveAs(File(OUT + "PSD/" + nm + ".psd"), po, true);
  var pn = new PNGSaveOptions(); pn.compression = 6;
  d.saveAs(File(OUT + "PNG/" + nm + ".png"), pn, true);
  log.push(nm + " " + d.width.as("px") + "x" + d.height.as("px"));
  d.close(SaveOptions.DONOTSAVECHANGES);
}
src.close(SaveOptions.DONOTSAVECHANGES);
log.join("\n");
