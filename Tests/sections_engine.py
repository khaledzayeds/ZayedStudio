import FreeCAD as A, Part
from pathlib import Path
import model as M,zayed_forms as F,body_ops

def run():
    d=A.newDocument()
    d.UndoMode=1
    s=M.sketch(d)
    M.profile(s,'box',(80,40))
    pad=M.solid(s,False,30)
    edges=[(pad,'Edge%d'%i) for i,e in enumerate(pad.Shape.Edges,1) if abs(e.Length-80)<1e-5]
    a,b=edges[0],edges[-1]
    surface=F.change(d,'Ruled surface',[a,b])
    print('references',surface.SectionLinks)
    assert surface.Shape.Area>0
    circle=M.sketch(d,body=body_ops.new(d))
    M.profile(circle,'circle',(40,20,30))
    circle.Placement=A.Placement(A.Vector(0,0,70),A.Rotation())
    d.recompute()
    top=(pad,'Face6')
    cap=F.change(d,'Planar face',[top])
    loft=F.change(d,'Surface loft',[top,circle])
    old=loft.Shape.Area
    path=str(Path(__file__).with_suffix('.FCStd'))
    d.saveAs(path)
    A.closeDocument(d.Name)
    d=A.openDocument(path)
    M.resize(d.Pad,-1,40)
    assert abs(d.ZSurfaceloft.Shape.Area-old)>1
    assert abs(d.ZPlanarface.Shape.Area-3200)<.01
    assert d.ZRuledsurface.Shape.isValid()
    assert len(F.sections(d.ZRuledsurface))==2
    print('PASS END')

if __name__=='__main__':run()
