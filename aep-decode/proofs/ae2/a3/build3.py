import sys, json, py_aep
out=sys.argv[1]
app=py_aep.new("26.0x67"); proj=app.project
data=proj.root_folder.add_comp("DATA3",100,100,1.0,2.0,10.0)
pr=proj.root_folder.add_comp("PROBES3",64,64,1.0,1.0,10.0)
pr.add_solid([0,0,0],"bg",64,64,1.0)
probes=[]
def P(label,layer,expr):
    i=len(probes)
    s=pr.add_solid([1,1,1],f"p{i}",8,8,1.0)
    s.transform.position.value=[(i%8)*8+4,(i//8)*8+4,0]
    s.transform.opacity.expression=f'try{{var L=comp("DATA3").layer("{layer}");Math.max(0,Math.min(100,({expr})));}}catch(e){{100}}'
    probes.append((i,label,layer,expr))
def mkdd(name, items, val, hack=False):
    l=data.add_null(); l.name=name
    dd=l.effects.add_property("ADBE Dropdown Control"); dd.name="DDX"
    m=next(x for x in dd.properties if x.match_name.endswith("-0001"))
    if items: m.property_parameters=items
    if hack: m.nb_options=9; m._max_value_fallback=9
    m.value=val
    print(name, m.property_parameters, m.value)
mkdd("DD5",["a","b","c","d","e"],5)
mkdd("DD3",None,5,hack=True)   # default 3 items, value 5 forced
mkdd("DD2",["a","b"],2)
for n in ("DD5","DD3","DD2"):
    P(n+" value*10",n,'L.effect("DDX")(1).value*10')
json.dump({"probes":probes},open(out+".json","w")); proj.save(out)
