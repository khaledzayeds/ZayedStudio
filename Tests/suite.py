import zayed_panels as z
from measure import test,read_dxf
from pathlib import Path
import json
App=z.App
def run():
    assert App.Version()[:2]==['26','3']
    d=App.openDocument(str(Path('Box-200-3.FCStd').resolve()))
    d.recompute()
    before=test(d,200,3,.15,'Box-200-3.dxf')
    p=d.BoxParameters
    p.Width=350
    d.recompute()
    test(d,350,3,.15)
    p.Thickness=4
    d.recompute()
    test(d,350,4,.15)
    snap=[(o.Shape.Volume,o.Shape.Area,len(o.Shape.Edges)) for o in z.panels(d)]
    p.Kerf=.25
    d.recompute()
    assert all(abs(a-b)<.00001 for o,s in zip(z.panels(d),snap) for a,b in zip(s,(o.Shape.Volume,o.Shape.Area,len(o.Shape.Edges))))
    z.export(d,'Tests/kerf-control.dxf')
    test(d,350,4,.25,'Tests/kerf-control.dxf')
    p.Kerf=.15
    d.recompute()
    z.export(d,'Box-350-4.dxf')
    after=test(d,350,4,.15,'Box-350-4.dxf')
    path=Path('Box-350-4.FCStd').resolve()
    d.saveAs(str(path))
    App.closeDocument(d.Name)
    d=App.openDocument(str(path))
    d.recompute()
    test(d,350,4,.15,'Box-350-4.dxf')
    # Force a real update after reopening, then revert it without saving.
    d.BoxParameters.Width=200
    d.recompute()
    test(d,200,4,.15)
    d.BoxParameters.Width=350
    d.recompute()
    test(d,350,4,.15)
    z.export(d,'Tests/after-reopen.dxf')
    assert Path('Tests/after-reopen.dxf').read_bytes()==Path('Box-350-4.dxf').read_bytes()
    App.closeDocument(d.Name)
    Path('Tests/measurements.json').write_text(json.dumps({'before':before,'after':after},indent=2))
    print('PASS AUTOMATED')
if __name__=='__main__':run()
