import py_aep
app=py_aep.new("26.0x67"); p=app.project
c=p.root_folder.add_comp("A5_X",64,64,1.0,2.0,25.0)
rq=p.render_queue
i=rq.add(c)
print(i.status, i.num_output_modules)
om=i.output_modules[0]
print(om.file, repr(om.file_template))
print(dict(i.get_settings()))
print(dict(om.get_settings()))
print(i.templates, i.log_type if hasattr(i,'log_type') else 'nolog')
print([a for a in dir(i) if not a.startswith('_')])
print([a for a in dir(om) if not a.startswith('_')])
