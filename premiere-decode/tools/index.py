import sys, pickle, xml.etree.ElementTree as ET, time
t=time.time()
root=ET.parse(sys.argv[1]).getroot()
byid={}; byuid={}
for i,el in enumerate(root):
    if 'ObjectID' in el.attrib: byid[el.attrib['ObjectID']]=i
    if 'ObjectUID' in el.attrib: byuid[el.attrib['ObjectUID']]=i
print('top-level',len(root),'ids',len(byid),'uids',len(byuid),round(time.time()-t,1),'s')
from collections import Counter
print(Counter(el.tag for el in root).most_common(60))
# sequences
for el in root:
    if el.tag=='Sequence':
        n=el.find('.//Node/Properties')
        name=el.findtext('Name') or el.findtext('.//Name')
        print('SEQ',el.attrib.get('ObjectUID'),repr(name))
