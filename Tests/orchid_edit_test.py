"""Open the example, benchmark viewport redraw, drag the middle guide and verify invalidation."""
from pathlib import Path
from time import perf_counter
from statistics import median
from PySide6 import QtCore as C,QtTest
import traceback
T=QtTest.QTest

def run(w):
    w.dirty=False
    w.load(Path(__file__).with_name('Orchid40.FCStd'),True)
    v=w.v
    objects=w.visible_objects(w.d)
    assert len(objects)==8
    times={True:[],False:[]}
    for cold in (True,False,False,True):
        if cold:v.formMeshes={}
        start=perf_counter()
        v.rebuild(objects,False)
        times[cold].append(perf_counter()-start)
        assert len(v.formMeshes)==8
        print('cold' if cold else 'warm',times[cold][-1],flush=True)
    print('viewport medians',median(times[True]),median(times[False]),flush=True)
    source=next(o for o in objects if o.Degrees==14)
    old=source.Shape.Volume
    before=dict(v.formMeshes)
    errors=[]
    def drag():
        dlg=w.edgeEditor
        try:
            dlg.toggle(7)
            dlg.frameView('iso')
            field=dlg.fields[2]
            x,y,a,b,_=next(e for e in dlg.arrowHits if e[-1]==field)
            k=v.devicePixelRatioF()
            start=C.QPoint(round(x/k),round((v.GetRenderWindow().GetSize()[1]-1-y)/k))
            end=start+C.QPoint(round(4*a/(a*a+b*b)/k),round(-4*b/(a*a+b*b)/k))
            T.mousePress(v,C.Qt.LeftButton,pos=start)
            T.mouseMove(v,end,50)
            T.qWait(180)
            T.mouseRelease(v,C.Qt.LeftButton,pos=end)
            T.qWait(240)
            assert not dlg.draft and dlg.apply.isEnabled() and abs(field.value()-15)<1
            T.mouseClick(dlg.apply,C.Qt.LeftButton)
        except Exception:
            errors.append(traceback.format_exc())
            dlg.reject()
    C.QTimer.singleShot(500,drag)
    w.form(source.Operation,source)
    assert not errors,errors
    assert abs(source.Shape.Volume-old)>.01 and source.Shape.isValid()
    assert v.formMeshes[source.Name][0].isEqual(source.Shape)
    assert not before[source.Name][0].isEqual(source.Shape)
    print('PASS END viewport drag and cache invalidation',flush=True)
    w.testing=False
