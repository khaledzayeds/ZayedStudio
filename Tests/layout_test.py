from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,traceback
from PySide import QtWidgets as W
from ribbon import cache
def run(z):
    folder=Path(__file__).resolve().parent
    out=folder/'layout.log'
    out.write_text('START\n')
    def log(s):
        with out.open('a',encoding='utf8') as f:print(s,file=f)
    def shot(name):
        Gui.updateGui()
        W.QApplication.processEvents()
        assert z.win.grab().save(str(folder/(name+'.png')))
        log(name+' '+str(z.win.width())+' '+str(z.win.height()))
    z.testing=True
    try:
        d=App.openDocument(str(folder.parent/'Loft.FCStd'))
        d.recompute()
        z.sync()
        z.selected=next(o.Name for o in d.Objects if getattr(o,'Operation','')=='Loft')
        z.sync()
        z.iso()
        for lang in ['ar','en']:
            if (lang=='ar')!=z.ar:z.switch()
            for i in range(30):
                if i in z.tabButtons:z.tabButtons[i].click()
                else:z.ribbon(i)
                assert z.tab==i
            for i,keys in [(1,['New Sketch','Finish','Dimension']),(5,['Extrude','Cut','Loft','Sweep','Revolve']),(11,['Fold','Unfold']),(21,['Quote']),(13,['Finger']),(6,['Ruled surface']),(25,['Spline 3D'])]:
                z.tabButtons[i].click()
                assert all(k in z.toolmap for k in keys),str(z.toolmap)
            z.tabButtons[1].click()
            shot('sketch-'+lang)
            z.tabButtons[5].click()
            assert z.tabButtons[5].isChecked()
            shot('workspace-'+lang)
        if not z.ar:z.switch()
        z.tabButtons[5].click()
        assert z.tabButtons[5].isChecked()
        z.iso()
        shot('workspace')
        log('PASS tabs, live actions and locale switch. Custom icons '+str(len(cache)))
    except Exception:log(traceback.format_exc())
    finally:
        z.testing=False
        log('END')
