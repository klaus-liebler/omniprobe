import sys,json
sys.path.insert(0,'tools')
from sexpr import parse,find,findall
t=parse(open(sys.argv[1]).read())[0]
model=json.load(open(sys.argv[2]))
got={}
for n in findall(find(t,'nets'),'net'):
    name=find(n,'name')[1]
    for nd in findall(n,'node'):
        got[(find(nd,'ref')[1],find(nd,'pin')[1])]=name.lstrip('/')
err=0
for ref,d in model.items():
    for pad,net in d['pads'].items():
        g=got.get((ref,pad))
        if net is None:
            if g and not g.startswith('unconnected'): print('NC but',ref,pad,g); err+=1
        elif g!=net: print('MISMATCH',ref,pad,net,g); err+=1
print('errors',err, 'nodes',len(got))
