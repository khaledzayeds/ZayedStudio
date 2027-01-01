"""Qt workflow for the dependency confirmation, constraint badges and construction."""
from PySide6 import QtCore as C,QtWidgets as W,QtTest,QtGui as G
from pathlib import Path
import traceback
Q=C.Qt
T=QtTest.QTest

def run(w):
    try:
        w.load(Path(__file__).parent/'Foundation.FCStd',True)
        tree=w.tree
        pos=tree.visualItemRect(w.nodes['Pad']).center()
        v=w.v
        errors=[];answers=[]
        def confirm(choice):
            dlg=W.QApplication.activeModalWidget()
            try:
                assert isinstance(dlg,W.QMessageBox)
                assert all(name in dlg.text() for name in ['Extrude 2','Sketch001']),dlg.text()
                answers.append(choice)
                T.mouseClick(dlg.button(choice),Q.LeftButton)
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        def menu():
            popup=W.QApplication.activePopupWidget()
            try:
                assert isinstance(popup,W.QMenu)
                C.QTimer.singleShot(200,lambda:confirm(W.QMessageBox.Cancel))
                point=popup.actionGeometry(popup.actions()[-1]).center()
                T.mouseClick(popup,Q.LeftButton,Q.NoModifier,point)
            except Exception:
                errors.append(traceback.format_exc())
                if popup:popup.close()
        T.mouseClick(tree.viewport(),Q.LeftButton,Q.NoModifier,pos)
        C.QTimer.singleShot(350,menu)
        event=G.QContextMenuEvent(G.QContextMenuEvent.Mouse,pos,tree.viewport().mapToGlobal(pos))
        W.QApplication.sendEvent(tree.viewport(),event)
        assert not errors and answers==[W.QMessageBox.Cancel] and w.d.getObject('Pad001'),(errors,answers)
        print('PASS menu and cancel')
        w.activateWindow()
        T.mouseClick(tree.viewport(),Q.LeftButton,Q.NoModifier,pos)
        tree.setFocus()
        T.qWait(200)
        C.QTimer.singleShot(300,lambda:confirm(W.QMessageBox.Yes))
        T.keyClick(tree,Q.Key_Delete)
        assert not errors and not w.d.getObject('Pad') and not w.d.getObject('Sketch001') and not w.d.getObject('Pad001'),(errors,answers,w.current,tree.hasFocus())
        T.qWait(100)
        T.keyClick(tree,Q.Key_Z,Q.ControlModifier)
        assert abs(w.d.Body.Shape.Volume-280492.04)<.01
        print('PASS context menu, cancel, dependency cascade and undo')
        w.dirty=False
        w.new()
        T.qWait(150)
        w.buttons['Rectangle'].click()
        a=v.rect().center()
        b=a+C.QPoint(140,80)
        T.mousePress(v,Q.LeftButton,Q.NoModifier,a)
        T.mouseMove(v,b,30)
        T.mouseRelease(v,Q.LeftButton,Q.NoModifier,b)
        s=w.item()
        def hit(x,y):
            T.mouseClick(v,Q.LeftButton,Q.NoModifier,C.QPoint(round(x),round(v.height()-1-y)))
        assert any(k[0]==1 for k in v.notes.badges),(v.mode,v.notes.badges,v.notes.labels,[(j,v.notes.project(p)) for j,_,p in v.notes.marks])
        _,x,y=next(k for k in v.notes.badges if k[0]==1)
        hit(x,y)
        assert v.notes.selection==('Constraint',1)
        T.keyClick(v,Q.Key_Delete)
        assert len(s.Constraints)==11
        def select():
            g=s.Geometry[0]
            hit(*v.notes.project(tuple((g.StartPoint+g.EndPoint)*.5)))
            assert v.notes.selection==('Geometry',0)
        select()
        T.qWait(150)
        btn=next(b for b in w.inspector.findChildren(W.QPushButton) if b.isVisible() and b.text()==w.t('Construction/إنشائي'))
        T.mouseClick(btn,Q.LeftButton)
        assert s.getConstruction(0)
        select()
        T.keyClick(v,Q.Key_Delete)
        assert s.GeometryCount==3
        w.buttons['Extrude'].click()
        assert len(v.notes.errors)>=2
        print('PASS badge delete, construction, line delete and visible open endpoints')
        print('PASS END')
    except Exception:traceback.print_exc()
    finally:w.testing=False
