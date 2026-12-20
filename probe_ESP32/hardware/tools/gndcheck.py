import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
fz=[z for z in b.Zones() if z.GetLayer()==pcbnew.F_Cu and not z.GetIsRuleArea()][0]
polys=fz.GetFilledPolysList(pcbnew.F_Cu)
vias=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetNetname()=='GND']
trk=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T and t.GetNetname()=='GND']
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname()!='GND' or p.GetAttribute()!=pcbnew.PAD_ATTRIB_SMD: continue
        pos=p.GetPosition()
        tr=[t for t in trk if p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd())]
        isl=[i for i in range(polys.OutlineCount()) if polys.Outline(i).Collide(pos, pcbnew.FromMM(0.6))]
        iv=any(polys.Outline(i).PointInside(v.GetPosition()) for i in isl for v in vias)
        if not iv: print(fp.GetReference(),p.GetNumber(), round(pcbnew.ToMM(pos.x)-100,2), round(pcbnew.ToMM(pos.y)-100,2), 'islands',isl,'tracks',len(tr))
