import sys,gzip,xml.etree.ElementTree as ET
from collections import Counter
r=ET.fromstring(gzip.open(sys.argv[1]).read()); top=list(r)
ids=[e.get('ObjectID') for e in top if e.get('ObjectID')]; uids=[e.get('ObjectUID') for e in top if e.get('ObjectUID')]
dup=len(ids)-len(set(ids))+len(uids)-len(set(uids)); ids=set(ids); uids=set(uids)
c=Counter()
for o in top:
    for e in o.iter():
        if (e.get('ObjectRef') and e.get('ObjectRef') not in ids) or (e.get('ObjectURef') and e.get('ObjectURef') not in uids):
            c[(o.tag,e.tag)]+=1
print('objects',len(top),'dup',dup,'dangling',sum(c.values()),c.most_common(5))
# blob refs without carrier
import re
t=gzip.open(sys.argv[1]).read().decode()
car={m.group(1) for m in re.finditer(r'BinaryHash="([^"]+)">[^<\s]',t)}
refs={m.group(1) for m in re.finditer(r'BinaryHash="([^"]+)"',t)}
print('hash refs w/o carrier',len(refs-car))
