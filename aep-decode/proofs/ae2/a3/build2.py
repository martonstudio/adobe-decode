import sys, json, py_aep
out=sys.argv[1]
app=py_aep.new("26.0x67"); proj=app.project
data=proj.root_folder.add_comp("DATA2",100,100,1.0,2.0,10.0)
pr=proj.root_folder.add_comp("PROBES2",64,64,1.0,1.0,10.0)
pr.add_solid([0,0,0],"bg",64,64,1.0)
probes=[]
def P(label,expr):
    i=len(probes)
    s=pr.add_solid([1,1,1],f"p{i}",8,8,1.0)
    s.transform.position.value=[(i%8)*8+4,(i//8)*8+4,0]
    s.transform.opacity.expression=f'try{{var L=comp("DATA2").layer("DD");Math.max(0,Math.min(100,({expr})));}}catch(e){{100}}'
    probes.append((i,label,"DD",expr))
l=data.add_null(); l.name="DD"
dd=l.effects.add_property("ADBE Dropdown Control"); dd.name="DDX"
m=next(x for x in dd.properties if x.match_name.endswith("-0001"))
m.property_parameters=["Alpha","Bravo","Charlie","Delta","Echo"]; m.value=5
for lab,e in [("value*10 (50)",'L.effect("DDX")(1).value*10'),
  ("propertyParameters.length*10",'L.effect("DDX")(1).propertyParameters.length*10'),
  ("menuItems.length*10",'L.effect("DDX")(1).menuItems.length*10'),
  ("items.length*10",'L.effect("DDX")(1).items.length*10'),
  ("String(prop).length",'String(L.effect("DDX")(1)).length'),
  ("valueAtTime(0)*10",'L.effect("DDX")(1).valueAtTime(0)*10'),
  ("effect(DDX)(1).name.length",'L.effect("DDX")(1).name.length*10'),
  ("(prop+\"\").length",'(L.effect("DDX")(1)+"").length')]:
    P(lab,e)
# default 3 item menu with value 5
l=data.add_null(); l.name="DDC"
dd=l.effects.add_property("ADBE Dropdown Control"); dd.name="DDX"
m2=next(x for x in dd.properties if x.match_name.endswith("-0001"))
try: m2.value=5; print("set 5 on 3-item ok", m2.value)
except Exception as e: print("3-item value 5:",e)
# misc py_aep calls
l=data.add_null(); l.name="MISC"; o=l.transform.opacity
o.value=50
print("can_add", o.can_add_to_motion_graphics_template(data))
try: print("add", o.add_to_motion_graphics_template(data))
except Exception as e: print("add err",type(e).__name__,e)
try: print("add_as", o.add_to_motion_graphics_template_as(data,"Op"))
except Exception as e: print("add_as err",type(e).__name__,e)
print("can_add after", o.can_add_to_motion_graphics_template(data))
for att in dir(data):
    if "template" in att.lower() or "mogrt" in att.lower() or "essential" in att.lower(): print("comp attr",att, getattr(data,att, None) if not callable(getattr(data,att)) else "")
o.set_value_at_time(0,10); o.set_value_at_time(1,20)
k=o.keyframes[0]; k.label=5; print("label", k.label, o.keyframes[1].label)
print("sel set:", [a for a in dir(k) if "select" in a.lower()])
print("alt", o.can_set_alternate_source, o.alternate_source)
try: o.alternate_source=data
except Exception as e: print("alt set err",type(e).__name__,e)
print("ess", o.essential_property_source)
json.dump({"probes":probes},open(out+".json","w"))
proj.save(out)
