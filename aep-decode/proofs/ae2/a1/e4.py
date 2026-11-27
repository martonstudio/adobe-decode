from h import *
import py_aep.enums as E
p = newproj()
print(type(p.xmp_packet), str(p.xmp_packet)[:80])
list(E.GpuAccelType), list(E.FootageTimecodeDisplayStartType)
print(list(E.GpuAccelType), list(E.FootageTimecodeDisplayStartType))
c = mkcomp(p, "E4"); cell(c, 0, value=100)
p.gpu_accel_type = E.GpuAccelType.SOFTWARE
p.footage_timecode_display_start_type = E.FootageTimecodeDisplayStartType.FTCS_START_0
p.transparency_grid_thumbnails = True
p.compensate_for_scene_referred_profiles = False
import xml.etree.ElementTree as ET
p.xmp_packet = ET.fromstring('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>a1 probe</dc:title></rdf:Description></rdf:RDF></x:xmpmeta>')
path = os.path.join(W, "e4_ui.aep")
if os.path.exists(path): os.remove(path)
p.save(path)
ok, out, errs = render(path, "E4", 0); print(ok, cells(out, 1), errs)
q = py_aep.parse(path).project
print(q.gpu_accel_type, q.footage_timecode_display_start_type, q.transparency_grid_thumbnails, q.compensate_for_scene_referred_profiles, q.xmp_packet is not None and q.xmp_packet.tag)
