"""Numerical reference, clearance, failed resize, persistence and round stock."""
import FreeCAD as A,Part
from pathlib import Path
import smart_joint as J,model as M,foundation,body_ops
V=A.Vector

def part(d,name,shape):
    obj=d.addObject('Part::Feature',name)
    obj.Shape=shape
    return obj

def fixture(d):
    a=part(d,'Rib',Part.makeBox(80,3,35,V(10,20,3)))
    b=part(d,'BasePlate',Part.makeBox(100,60,3))
    return a,b

def pair(a,b):
    e=next('Edge%d'%i for i,v in enumerate(a.Shape.Edges,1)
           if v.Length>40 and abs(v.CenterOfMass.z-3)<1e-6)
    return (a,e),(b,'Face6')

def run():
    d=A.newDocument()
    d.UndoMode=1
    a,b=fixture(d)
    links=pair(a,b)
    o=J.apply(*links,J.DEFAULTS)
    def check(t,s):
        for obj,x in zip((d.TabResult,d.SlotResult),(t,s)):
            assert abs(obj.Shape.Volume-x)<1e-5 and obj.Shape.isValid(),(obj.Name,obj.Shape.Volume,x)
    check(8670,17730)
    anchors=[]
    x,y=J.build(*links,dict(J.DEFAULTS,Skipped=[1]),anchors)
    assert len(anchors)==3 and abs(x.Volume-8580)<1e-5 and abs(y.Volume-17820)<1e-5
    try:J.build(*links,dict(J.DEFAULTS,Skipped=[0,1,2]))
    except ValueError:pass
    else:raise AssertionError('Empty joint accepted')
    nut,base=J.build(*links,dict(J.DEFAULTS,Count=2,Fastener=1))
    assert abs(base.Volume-(17820-3*3.14159265359*1.6**2))<1e-5
    assert abs(nut.Volume-(8580-3*(3.2*6+5.7*2.6)))<1e-5
    from flat_parts import extract
    parts=extract([d.TabResult,d.SlotResult],3,.16)
    assert abs(parts[1][2]-100.16)<1e-5 and abs(parts[1][3]-60.16)<1e-5
    for loop in parts[1][1][:-1]:
        x,y=zip(*loop)
        assert abs(max(x)-min(x)-9.84)<1e-5 and abs(max(y)-min(y)-2.84)<1e-5
    base_shape=b.Shape
    try:
        with M.transaction(d,'Interference',b):
            b.Shape=base_shape.cut(Part.makeCylinder(1,3,V(50,21.5,0)))
    except ValueError:pass
    else:raise AssertionError('Existing hole accepted')
    check(8670,17730)
    assert body_ops.operands(d)=={a.Name,b.Name}
    J.apply(*links,dict(Clearance=.2,StartMargin=4.,EndMargin=2.,Depth=2.),o)
    check(8580,18000-3*10.2*3.2*2)
    J.apply(*links,dict(ToolDiameter=1.,Reverse=True),o)
    assert d.SlotResult.Shape.Volume<18000-3*10.2*3.2*2
    J.apply(*links,dict(Suppressed=True),o)
    check(8400,18000)
    J.apply(*links,J.DEFAULTS,o)
    with M.transaction(d,'Resize',a):
        a.Shape=Part.makeBox(86,4,35,V(10,20,3))
    check(86*4*35+360,17640)
    try:
        with M.transaction(d,'Failed resize',a):
            a.Shape=Part.makeBox(20,4,35,V(10,20,3))
    except ValueError:pass
    else:raise AssertionError('Short edge accepted')
    check(86*4*35+360,17640)
    path=str(Path(__file__).resolve().parent/'SmartEngine.FCStd')
    d.saveAs(path)
    A.closeDocument(d.Name)
    d=A.openDocument(path)
    o=d.SmartJoint
    J.apply(*J.refs(o),dict(Count=2),o)
    check(86*4*35+240,17760)
    foundation.remove(foundation.dependents(o))
    assert not d.getObject('SlotResult')
    d.undo()
    d.recompute()
    check(86*4*35+240,17760)
    p=V(40,30,3)
    tube=part(d,'Ring',Part.makeCylinder(20,12,p).cut(Part.makeCylinder(17,12,p)))
    x,y=J.build(*pair(tube,d.BasePlate),J.DEFAULTS)
    assert abs(x.Volume-tube.Shape.Volume-270)<1e-5 and abs(y.Volume-17730)<1e-5
    s=V(10,20,3)
    wire=Part.makePolygon([s,s+V(80,0,0),s+V(80,3,0),s+V(0,3,0),s])
    tilted=part(d,'Tilted',Part.Face(wire).extrude(V(0,12,24)))
    x,y=J.build(*pair(tilted,d.BasePlate),J.DEFAULTS)
    assert abs(y.Volume-17595)<1e-5 and x.common(y).Volume<1e-6
    d=A.newDocument()
    d.UndoMode=1
    links=pair(*fixture(d))
    o=J.apply(*links,dict(J.DEFAULTS,Fastener=2))
    assert len(d.WedgeKeys.Shape.Solids)==3
    assert len(extract([d.TabResult,d.SlotResult,d.WedgeKeys],3))==5
    J.apply(*links,dict(Suppressed=True),o)
    assert d.WedgeKeys.Shape.isNull()
    J.apply(*links,dict(Suppressed=False),o)
    assert len(d.WedgeKeys.Shape.Solids)==3
    print('PASS END')

if __name__=='__main__':run()
