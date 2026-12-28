import traceback,math
from pathlib import Path
import FreeCAD as App, FreeCADGui as Gui, forms_ui as U
from PySide import QtCore as C, QtWidgets as W
folder=Path(__file__).resolve().parent
def run(z):
    z.testing=True
    out=folder/'forms-gui.log'
    out.write_text('START\n')
    def log(s):
        with out.open('a',encoding='utf8') as f:print(s,file=f)
    def shot(name):
        z.trimHost()
        Gui.updateGui()
        log(name+' width '+str(z.win.width()))
        W.QApplication.processEvents()
        assert z.win.grab().save(str(folder/(name+'.png')))
    def cmd(i,n,expected,edit=None):
        z.ribbon(i)
        errors=[]
        def enter():
            dlg=W.QApplication.activeModalWidget()
            try:
                assert isinstance(dlg,U.FormDialog),str(dlg)
                if edit:edit(dlg)
                dlg.ok.click()
                if not dlg.resultObject:raise ValueError(dlg.warning.text())
            except Exception:
                errors.append(traceback.format_exc())
                if dlg:dlg.reject()
        C.QTimer.singleShot(160,enter)
        z.toolmap[n].click()
        if errors:raise RuntimeError(errors[0])
        o=z.item()
        assert o and o.Operation==expected and o.Shape.isValid(),str(o)
        log('PASS '+expected)
        return o
    def save(name):
        d=z.doc()
        fn=str(folder.parent/(name+'.FCStd'))
        d.saveAs(fn)
        App.closeDocument(d.Name)
        return fn
    try:
        if not z.ar:z.switch()
        z.ribbon(24)
        z.toolmap['Loft example'].click()
        sample=z.item()
        with U.M.transaction(z.doc(),'Remove example result'):z.doc().removeObject(sample.Name)
        def sections(w):
            for _ in range(3):w.append(None)
        o=cmd(24,'Loft','Loft',sections)

        assert o.Operation=='Loft'
        initial=o.Shape.Volume
        s=o.Sources[1]
        U.select(z,s)
        z.inputs[2].setValue(134)
        z.applyButtons[2].click()
        assert abs(o.Shape.Volume-initial)>1
        log('PASS loft edit from tree')
        U.select(z,o)
        fn=save('Loft')
        z.new()
        sp=cmd(25,'Spline 3D','Spline 3D')
        cmd(25,'Bezier','Bezier',lambda w:w.coords.setPlainText('120 40 0\n170 60 40\n120 100 80\n155 110 120'))
        cmd(6,'Ruled surface','Ruled surface')
        shot('surface')
        save('Surface')
        z.new()
        z.begin('XY')
        z.quick('circle',(60,40,20))
        z.finish()
        cmd(25,'Spline 3D','Spline 3D')
        cmd(24,'Sweep','Sweep')
        shot('sweep')
        save('Sweep')
        z.new()
        z.begin('XY')
        z.quick('circle',(45,30,30))
        z.finish()
        z.switch()
        o=cmd(5,'Revolve','Revolve',lambda w:w.angle.setValue(270))
        assert abs(o.Shape.Volume-1.5*math.pi**2*45*225)<.1
        shot('revolve')
        save('Revolve')
        d=App.openDocument(fn)
        d.recompute()
        U.F.check(d)
        if not z.ar:z.switch()
        z.ribbon(24)
        U.select(z,next(ob for ob in d.Objects if U.F.ours(ob)))
        shot('loft')
        log('PASS reopened loft')
    except Exception:log(traceback.format_exc())
    finally:
        z.testing=False
        log('END')
