from time import perf_counter as now
from pathlib import Path
import os,face_ops as F
from PySide6 import QtTest
def run(w):
    w.load(Path(os.environ['STUDIO_ASSEMBLY']),True)
    QtTest.QTest.qWait(400)
    objects=[o for o in w.visible_objects(w.d) if o.Shape.Solids]
    o=max(objects,key=lambda o:len(o.Shape.Faces))
    print('solids',len(objects),o.Label,len(o.Shape.Faces))
    f=max(o.Shape.Faces,key=lambda f:f.Area)
    pts,tris=f.tessellate(.12)
    p=tuple(sum((pts[i] for i in max(tris,key=lambda t:(pts[t[1]]-pts[t[0]]).cross(pts[t[2]]-pts[t[0]]).Length)),pts[0]*0)/3)
    import cProfile,pstats
    prof=cProfile.Profile()
    for i in range(4):
        t=now()
        key=F.nearest(o,p)
        end=now()
        if i==3:prof.enable()
        w.chooseFace(o.Name,p)
        if i==3:prof.disable()
        print('ms',key,round((end-t)*1000,2),round((now()-end)*1000,2),w.face,flush=True)
        assert w.face==(o.Name,key)
    pstats.Stats(prof).sort_stats('tottime').print_stats(12)
    print('PASS END')
