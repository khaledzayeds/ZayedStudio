"""Start with Gable58.FCStd produced by gable58_test in the same disposable Tests folder."""
from pathlib import Path
import traceback
from PySide6 import QtCore as C, QtWidgets as W, QtTest, QtGui as G



T=QtTest.QTest
Q=C.Qt
root=Path(__file__).parent

def run(w):
    v=w.v
    w.dirty=False
    w.load(root/'Gable58.FCStd',True)
    w.ribbon(0)
    import component_motion as CM, model as M,flat_parts
    from unittest.mock import patch
    import sys
    sys.path.insert(0,str(root.parent/'P1'/'vector_deps'))
    import ezdxf
    def click(b):
        T.qWait(130)
        assert b.isVisible() and b.isEnabled(),b.text()
        T.mouseClick(b,Q.LeftButton)
        T.qWait(180)
    def execute(b,fn):
        errors=[]
        def go():
            panel=getattr(w,"edgeEditor",None) or W.QApplication.activeModalWidget()
            try:fn(panel)
            except Exception:
                errors.append(traceback.format_exc())
                if panel:panel.reject()
        C.QTimer.singleShot(500,go)
        click(b)
        assert not errors,errors
    def point(x,y,z=0):
        v.r.SetWorldPoint(x,y,z,1)
        v.r.WorldToDisplay()
        a,b,_=v.r.GetDisplayPoint()
        scale=v.devicePixelRatioF()
        pos=C.QPoint(round(a/scale),round((v.GetRenderWindow().GetSize()[1]-1-b)/scale))
        assert v.rect().contains(pos),pos
        return pos
    def depth(panel):
        panel.length.setValue(3)
        T.qWait(400)
        click(panel.apply)
    def outline(vertices):
        click(w.rowTools[1,'Line'])
        for x,y in vertices+[vertices[0]]:
            p=point(x,y)
            T.mouseMove(v,p,20)
            T.mouseClick(v,Q.LeftButton,Q.ShiftModifier,pos=p)
            T.qWait(45)
        T.qWait(100)
        print('loop',w.item().Name,getattr(w.item(),'GeometryCount',0),w.pencil.tool,flush=True)
    names=['Front','Back','Base','Side L','Side R','Panel L','Panel R']
    d=w.d
    M.bodies(d)[0].Label=names[0]
    for i,(x,y) in enumerate([(100,50),(110,80),(50,64),(50,64),(64,80),(64,80)],1):
        click(w.rowTools[7,'New body'])
        outline([(0,0),(x,0),(x,y)]+([(50,80)] if i==1 else [])+[(0,y)])
        click(w.rowTools[1,'Finish'])
        execute(w.rowTools[0,'Extrude'],depth)
        M.owner(w.item()).Label=names[i]
        print('board',i,w.item().Shape.BoundBox,flush=True)
    d.saveAs(str(root/'Boards59.FCStd'))
    def send(p):
        assert len(p.selected())==7
        p.apply.click()
    execute(w.send[0],send)
    parts=[o for o in d.Objects if CM.ours(o)]
    poses=[[0,-38.5,41.5,90,0,0],[0,28.5,41.5,90,0,0],[-5,-5,0,0,0,0],
           [-23.5,3,26.5,0,90,0],[73.5,3,26.5,0,90,0]]
    for i,obj in enumerate(parts):
        w.pick(obj.Name)
        def move(p):
            assert p.obj==obj
            if i<5:p.setValues(poses[i])
            else:
                p.seat.click()
                assert not p.apply.isEnabled()
                for g,y in zip(parts[:2],(1.5,68.5)):
                    p.pick(g.Name,(25 if i==5 else 75,y,68))
            assert p.apply.isEnabled(),p.info.text()
            p.apply.click()
        execute(w.buttons['Move component'],move)
        print(obj.Label,obj.Shape.BoundBox,flush=True)
    v.view('iso')
    d.saveAs(str(root/'Placed59.FCStd'))
    for idx in (2,5,6):
        def batch(p):
            p.base.setCurrentIndex(p.base.findData(parts[idx].Name))
            p.count.setValue(2)
            p.width.setValue(8)
            p.gap.setValue(.1)
            pairs,_=p.args()
            print('contacts',idx,len(pairs),flush=True)
            assert len(pairs)==(4 if idx==2 else 2)
            p.timer.stop()
            p.preview()
            assert p.apply.isEnabled(),p.info.text()
            p.apply.click()
        errors=[]
        def work():
            try:batch(w.edgeEditor)
            except Exception:
                errors.append(traceback.format_exc())
                w.edgeEditor.reject()
        action=next(a for m in w.moreMenus for a in m.actions() if a.text()=='Batch joints')
        C.QTimer.singleShot(350,work)
        action.trigger()
        assert not errors,errors
        print('joints',idx,flush=True)
        w.ribbon(6)
    v.view('iso')
    T.qWait(300)
    path=root/'House59.FCStd'
    d.saveAs(str(path))
    w.dirty=False
    w.new()
    w.load(path,True)
    capture(w)
    visible=[o for o in w.visible_objects(w.d) if o.Shape.Solids]
    assert len(visible)==7
    for i,o in enumerate(visible):
        for other in visible[:i]:
            assert o.Shape.common(other.Shape).Volume<1e-5
    assert len(flat_parts.extract(visible,3))==7
    joints=[o for o in w.d.Objects if hasattr(o,'TabEdge')]
    assert len(joints)==8
    print('reopened',flush=True)
    click(w.spaces[3])
    output=root/'House59.dxf'
    def export(panel):
        click(panel.build)
        assert len(panel.placed)==7,panel.info.text()
        click(panel.nextStep)
        with patch.object(w,'output',return_value=str(output)):
            click(panel.outputs[0])
        panel.reject()
    execute(w.rowTools[5,'Prepare for laser'],export)
    lines=list(ezdxf.readfile(output).modelspace().query('LWPOLYLINE'))
    print('loops',len(lines),flush=True)
    assert len(lines)==27 and all(e.closed for e in lines)
    w.dirty=False
    print('PASS END')

def capture(w,filename='House59.png'):
    from vtkmodules.vtkRenderingCore import vtkWindowToImageFilter
    from vtkmodules.util.numpy_support import vtk_to_numpy
    import numpy as np
    w.ribbon(6)
    v=w.v
    v.view('iso')
    T.qWait(300)
    v.draw()
    grab=vtkWindowToImageFilter()
    grab.SetInput(v.GetRenderWindow())
    grab.SetInputBufferTypeToRGB()
    grab.ReadFrontBufferOff()
    grab.Update()
    frame=grab.GetOutput()
    width,height,_=frame.GetDimensions()
    rgb=vtk_to_numpy(frame.GetPointData().GetScalars()).reshape(height,width,3)
    rgb=np.ascontiguousarray(rgb[::-1])
    assert rgb.std()>8
    image=G.QImage(rgb.data,width,height,width*3,G.QImage.Format_RGB888)
    im=w.grab()
    p=G.QPainter(im)
    p.drawImage(v.mapTo(w,C.QPoint()),image)
    p.end()
    assert im.save(str(root/filename))
