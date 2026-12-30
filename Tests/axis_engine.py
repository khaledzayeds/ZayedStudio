"""Axis alignment, relocation, collision rollback, persistence and old planar links."""
import FreeCAD as A,Part
from pathlib import Path
import face_mate as F, model as M, body_ops as B, foundation
V=A.Vector

def fixture(d):
    s=M.sketch(d)
    M.profile(s,'circle',(50,50,80))
    wheel=M.solid(s,False,8)
    hole=M.sketch(d,face=M.topface(wheel))
    M.profile(hole,'circle',(50,50,14))
    hub=M.solid(hole,True,10,False,True)
    pin=M.sketch(d,plane='YZ',body=B.new(d))
    M.profile(pin,'circle',(0,0,12))
    shaft=M.solid(pin,False,60)
    return hub,shaft,hole

def cyl(o,r):
    return o,next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if isinstance(f.Surface,Part.Cylinder) and abs(f.Surface.Radius-r)<1e-6)

def run():
    d=A.newDocument();d.UndoMode=1
    a,b,s=fixture(d)
    source=b.Shape.BoundBox.Center
    x=F.apply(cyl(a,7),cyl(b,6),[0,0,3,30],concentric=True)
    assert (b.Shape.BoundBox.Center-source).Length<1e-6
    def check(obj,pos):
        assert (obj.Shape.BoundBox.Center-V(*pos)).Length<1e-5,obj.Shape.BoundBox
        assert abs(obj.Shape.BoundBox.ZLength-60)<1e-5
    check(x,(50,50,7))
    M.resize(s,0,55)
    check(x,(55,50,7))
    try:M.resize(s,2,10)
    except ValueError:pass
    else:raise AssertionError('Undersized hole accepted')
    check(x,(55,50,7))
    assert abs(s.Constraints[2].Value-14)<1e-6
    local_axis=b.Shape.Placement.Rotation.inverted().multVec(V(1,0,0))
    before=x.Shape.Placement.Rotation.multVec(local_axis)
    F.apply(*F.links(x),[0,0,-2,90],x,True,True)
    check(x,(55,50,2))
    after=x.Shape.Placement.Rotation.multVec(local_axis)
    assert (b.Shape.BoundBox.Center-source).Length<1e-6
    assert abs(before.z)>.99 and before.dot(after)<-.99,(before,after)
    d.undo()
    check(x,(55,50,7))
    d.redo()
    file=str(Path(__file__).with_suffix('.FCStd'))
    d.saveAs(file);A.closeDocument(d.Name)
    d=A.openDocument(file)
    x=d.AxisMate
    assert x.ReverseAxis and F.axial(x)
    check(x,(55,50,2))
    M.resize(d.Pad,-1,12)
    check(x,(55,50,4))
    foundation.remove([x])
    assert d.Pad001.Visibility
    print('PASS END')

if __name__=='__main__':run()
