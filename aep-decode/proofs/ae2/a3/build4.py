import py_aep
from py_aep.enums import KeyframeInterpolationType as KI
app=py_aep.new("26.0x67"); proj=app.project
c=proj.root_folder.add_comp("MG4",100,100,1.0,2.0,10.0)
l=c.add_solid([1,1,1],"S",100,100,1.0)
print(l.transform.opacity.add_to_motion_graphics_template(c), l.transform.position.add_to_motion_graphics_template_as(c,"MyPos"))
o=l.transform.opacity
o.set_value_at_time(0,10); o.set_value_at_time(1,20); o.keyframes[0].label=5; o.keyframes[1].label=9
proj.save("t4.aep")
p2=py_aep.parse("t4.aep").project
c2=next(x for x in p2.compositions if x.name=="MG4")
print(c2.motion_graphics_template_controller_count, c2.motion_graphics_template_controller_names)
print([k.label for k in c2.layers[0].transform.opacity.keyframes])
