import sys, py_aep
out=sys.argv[1]
app=py_aep.new("26.0x67"); p=app.project
FONT=r"C:\Windows\Fonts\bahnschrift.ttf"
def mk(name, wght):
    c=p.root_folder.add_comp(name,200,80,1.0,1.0,10.0)
    c.add_solid([0,0,0],"bg",200,80,1.0)
    t=c.add_text("HHH")
    sp=t.text.source_text; d=sp.value
    d.font="Bahnschrift"; d.font_size=60; d.fill_color=[1,1,1]; d.apply_fill=True
    sp.value=d
    t.transform.position.value=[10,65,0]
    if wght is not None:
        an=t.text["ADBE Text Animators"].add_property("ADBE Text Animator")
        grp=an["ADBE Text Animator Properties"]
        ax=grp.add_variable_font_axis("wght", font_file=FONT)
        print(name, ax.name, ax.axis_tag, ax.min_value, ax.max_value, ax.value)
        ax.value=wght
        print([x.match_name for x in an.properties])
        print("selectors", [x.match_name for x in an["ADBE Text Selectors"].properties] if an.property("ADBE Text Selectors") else None)
    return c
mk("VFC",None); mk("VF300",300); mk("VF700",700)
p.save(out)
