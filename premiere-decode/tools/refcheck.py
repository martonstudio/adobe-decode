import sys,xml.etree.ElementTree as ET
from collections import Counter
r=ET.parse(sys.argv[1]).getroot(); top=list(r)
ids={e.get('ObjectID') for e in top}; uids={e.get('ObjectUID') for e in top}
c=Counter()
for o in top:
    for e in o.iter():
        if (e.get('ObjectRef') and e.get('ObjectRef') not in ids) or (e.get('ObjectURef') and e.get('ObjectURef') not in uids):
            c[(o.tag,e.tag)]+=1
print(sum(c.values()), c.most_common(8))
