from pathlib import Path
import traceback,FreeCAD as App,FreeCADGui as Gui
import workshop_ui as U
from PySide import QtWidgets as W
folder=Path(__file__).parent
def run(z):
    z.testing=True
    def log(line):
        with open(folder/'sheet-form.log','a',encoding='utf8') as f:print(line,file=f)
    try:
        (folder/'sheet-form.log').write_text('START\n')
        def shot(obj,name):
            W.QApplication.processEvents()
            assert obj.grab().save(str(folder/(name+'.png')))
        z.ribbon(11)
        z.toolmap['Single bend'].click()
        o=U.current(z)
        z.sheetInputs[5].setValue(-65)
        z.sheetApply.click()
        assert U.S.values(o)[5]==-65 and o.Shape.isValid()
        z.toolmap['Unfold'].click()
        assert o.Flat
        z.toolmap['Fold'].click()
        assert not o.Flat
        log('PASS buttons, apply, unfold, fold')
        z.sheetInputs[5].setValue(90)
        z.sheetApply.click()
        z.switch()
        z.sync()
        shot(z.win,'sheet-other')
        z.switch()
        z.ribbon(21)
        log('cost '+str(list(z.toolmap)))
        dlg=U.Pricing(z)
        dlg.show()
        assert dlg.edits[0].value()==260
        for f,v in zip(dlg.edits[1:],[1000,1000,1000,30,60,20,0,14,20,2]):f.setValue(v)
        log(str(dlg.result))
        assert abs(dlg.result[-1]-200)<1e-6
        shot(dlg,'estimate')
        dlg.persist()
        d=App.ActiveDocument
        fn=str(folder/'Design.FCStd')
        d.saveAs(fn)
        App.closeDocument(d.Name)
        d=App.openDocument(fn)
        d.recompute()
        dlg=U.Pricing(z)
        assert abs(dlg.result[-1]-200)<1e-6
        log('PASS pricing + save + reopen')
        dlg.close()
        App.closeDocument(d.Name)
        App.openDocument(str(folder.parent/'Sheet-Bend.FCStd'))
        if not z.ar:z.switch()
        U.show(z)
        shot(z.win,'sheet-studio')
        log('PASS restored sheet')
    except Exception:
        log(traceback.format_exc())
    finally:
        z.testing=False
        log('END')
