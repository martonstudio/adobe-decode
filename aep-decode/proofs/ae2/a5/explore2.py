import py_aep
from py_aep.models.renderqueue.output_module import OutputModule
app=py_aep.new("26.0x67"); p=app.project
c=p.root_folder.add_comp("A5_X",64,64,1.0,2.0,25.0)
i=p.render_queue.add(c); om=i.output_modules[0]
print(type(i.log_type), list(type(i.log_type)))
print(type(om.post_render_action), list(type(om.post_render_action)))
import inspect
src=inspect.getsource(OutputModule)
import re
i0=src.find('_format = ChunkField'); print(src[i0:i0+400])
from py_aep.enums import *
