"""Upgrade an older reference file on edit. Save to an isolated copy."""
import FreeCAD as A,Part
from pathlib import Path
import smart_joint as J
import model as M

def run():
    source=Path(__file__).with_name('Smart36.FCStd')
    d=A.openDocument(str(source))
    joint=d.SmartJoint
    assert not hasattr(joint,'Skipped')
    assert not J.settings(joint)['Skipped']
    J.apply(*J.refs(joint),dict(Skipped=[1]),joint)
    assert abs(d.TabResult.Shape.Volume-8580)<1e-5
    assert abs(d.SlotResult.Shape.Volume-17820)<1e-5
    path=str(source.with_name('Skipped37.FCStd'))
    d.saveAs(path)
    A.closeDocument(d.Name)
    d=A.openDocument(path)
    assert list(d.SmartJoint.Skipped)==[1]
    M.resize(d.Pad,-1,4)
    assert abs(d.TabResult.Shape.Volume-(80*4*35+320))<1e-5
    assert abs(d.SlotResult.Shape.Volume-23680)<1e-5
    J.apply(*J.refs(d.SmartJoint),dict(Skipped=[]),d.SmartJoint)
    assert abs(d.SlotResult.Shape.Volume-23520)<1e-5
    A.closeDocument(d.Name)
    print('PASS END')

if __name__=='__main__':run()
