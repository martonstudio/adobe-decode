import py_aep
app=py_aep.new("26.0x67"); p=app.project
c=p.root_folder.add_comp("DATA",100,100,1.0,10.0,10.0)
l=c.add_null(); l.name="N"
pos=l.transform.position
for t,v in [(0,[10,10,0]),(1,[50,80,0]),(2,[90,10,0])]: pos.set_value_at_time(t,v)
for k in pos.keyframes:
    print(k.time,k.value,k.in_interpolation_type,k.out_interpolation_type,k.spatial_auto_bezier,k.spatial_continuous,k.temporal_auto_bezier,k.temporal_continuous,k.roving,k.in_spatial_tangent,k.out_spatial_tangent,k.label)
op=l.transform.opacity
for t,v in [(0,0),(1,30),(2,100)]: op.set_value_at_time(t,v)
for k in op.keyframes:
    print(k.time,k.value,k.in_interpolation_type,k.out_interpolation_type,k.temporal_auto_bezier,k.temporal_continuous,k.in_temporal_ease,k.out_temporal_ease)
fx=l.effects.add_property("ADBE Invert"); print(fx.name,fx.match_name)
d=fx.duplicate(); print(d.name,[e.name for e in l.effects.properties])
dd=l.effects.add_property("ADBE Dropdown Control"); print(dd.match_name,[x.match_name for x in dd.properties])
try:
    l.transform.opacity.essential_property_source=1
except Exception as e: print("ess",type(e).__name__,e)
