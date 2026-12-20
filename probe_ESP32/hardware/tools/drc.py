import pcbnew,sys,re,collections
b=pcbnew.LoadBoard(sys.argv[1])
pcbnew.WriteDRCReport(b,sys.argv[2],pcbnew.EDA_UNITS_MILLIMETRES,True)
t=open(sys.argv[2]).read()
kinds=collections.Counter(re.findall(r'^\[(\w+)\]',t,re.M))
print(kinds)
m=re.search(r'\*\* Found (\d+) unconnected',t); print(m.group(0) if m else '')
