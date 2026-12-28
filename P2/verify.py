import studio as S
import math,traceback,time
from studio import Gui,App,C,W,M,root,log
def run(z):
    z.testing=True
    try:
        d=App.ActiveDocument
        log('test '+d.Name)
        s=z.begin('XY')
        log('edit mode '+str(z.editing()))
        z.quick('box',(120,80))
        log('sketch ready')
        z.finish()
        p=z.extrude(False,[10,False])
        log('pad '+str(p.Shape.Volume))
        Gui.Selection.addSelection(p,M.topface(p)[1])
        c=z.begin()
        z.quick('circle',(60,40,20))
        z.finish()
        f=z.extrude(True,[5,False,False])
        log('cut '+str(f.Shape.Volume))
        for o,key,val in [(s,9,140),(p,-1,12),(f,-1,6),(c,2,24)]:
            z.onItem(z.nodes[o.Name],False)
            w=z.inputs[key];w.setValue(val)
            z.applyButtons[key].click()
        assert abs(f.Shape.Volume-(140*80*12-math.pi*144*6))<.001
        log('dims pass')
        path=str(root/('Demo-'+str(time.time_ns())+'.FCStd'))
        d.saveAs(path)
        App.closeDocument(d.Name)
        d=App.openDocument(path)
        z.sync()
        assert abs(d.Body.Shape.Volume-(140*80*12-math.pi*144*6))<.001
        z.onItem(z.nodes['Sketch'],False)
        z.iso()
        log('PASS saved reopened '+path)
        def photo():
            try:
                z.fit()
                Gui.updateGui()
                log('image '+str(z.win.grab().save(str(root/('AR.png' if z.ar else 'EN.png')))))
                if z.ar:
                    z.switch()
                    C.QTimer.singleShot(1400,photo)
                else:
                    z.switch()
                    z.new()
                    log('BLANK '+App.ActiveDocument.Name)
            except Exception:log(traceback.format_exc())
        C.QTimer.singleShot(2500,photo)
    except Exception:log(traceback.format_exc())
    finally:z.testing=False
