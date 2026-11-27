import py_aep
app=py_aep.new("26.0x67"); p=app.project
c=p.root_folder.add_comp("C",100,100,1.0,1.0,10.0)
t=c.add_text("Hello")
doc=t.text.source_text.value
print(doc.font)
print([x.match_name for x in t.text.properties])
l=c.add_null()
o=l.transform.opacity
for f in ("can_add_to_motion_graphics_template",):
    print(f, getattr(o,f)(c))
try: print(o.alternate_source, o.can_set_alternate_source())
except Exception as e: print("alt",e)
