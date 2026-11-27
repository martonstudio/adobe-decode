import py_aep
app=py_aep.new("26.0x67"); proj=app.project
c=proj.root_folder.add_comp("MG5",100,100,1.0,2.0,10.0)
l=c.add_solid([1,1,1],"S",100,100,1.0)
print(l.transform.position.can_add_to_motion_graphics_template(c))
print(l.transform.opacity.add_to_motion_graphics_template_as(c,"MyOp"))
proj.save("t5.aep")
c2=next(x for x in py_aep.parse("t5.aep").project.compositions if x.name=="MG5")
print(c2.motion_graphics_template_controller_count, c2.motion_graphics_template_controller_names)
