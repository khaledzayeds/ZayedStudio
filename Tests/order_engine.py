"""Compare actual manufactured coordinates, independent of operation order."""
import FreeCAD as A,Part,smart_joint as J,flat_parts,artwork,model as M
from Core import flat_layout as L,vector_art
import ezdxf
from pathlib import Path
V=A.Vector
def face(o):
    return next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1)
                if isinstance(f.Surface,Part.Plane) and f.normalAt(0,0).z>.99 and f.Area>1000)
def decorate(o):
    return artwork.apply(o,face(o),dict(filename='sample.svg',x=-35,y=10,angle=0,
        normal=[0,0,1],width=10,height=6,depth=.25,stroke=.3,
        paths=[dict(op='Engrave',points=[[0,0],[1,1]]),
               dict(op='Cut',points=[[2,0],[3,0],[3,1],[2,1],[2,0]])]))
def run(first):
    d=A.newDocument()
    d.UndoMode=1
    rib=d.addObject('Part::Feature','Rib')
    rib.Shape=Part.makeBox(80,3,35,V(10,20,3))
    base=d.addObject('Part::Feature','BasePlate')
    base.Shape=Part.makeBox(100,60,3)
    if first:base=decorate(base)
    key=next('Edge%d'%i for i,e in enumerate(rib.Shape.Edges,1) if e.Length>40 and abs(e.CenterOfMass.z-3)<1e-6)
    j=J.apply((rib,key),(base,face(base)),J.DEFAULTS)
    out=d.SlotResult if first else decorate(d.SlotResult)
    def check(count):
        p=flat_parts.extract([out],3)[0]
        assert len(p[1])==count+2 and len(p[1].marks)==1
        path=Path(__file__).with_suffix('.dxf')
        L.write(path,L.pack([p],150,100,2,False),150,100)
        rows=list(ezdxf.readfile(path).modelspace())
        assert rows[0].dxf.layer=='ENGRAVE' and not rows[0].closed
        assert list(rows[0].get_points('xy'))==[(17.,42.),(27.,48.)]
        return sorted((e.dxf.layer,sorted((round(x,5),round(y,5)) for x,y in e.get_points('xy'))) for e in rows)
    initial=check(3)
    J.apply(*J.refs(j),dict(Count=2,Width=12),j)
    changed=check(2)
    name=out.Name
    file=str(Path(__file__).with_suffix('.FCStd'))
    d.saveAs(file)
    A.closeDocument(d.Name)
    d=A.openDocument(file)
    out=d.getObject(name)
    assert changed==check(2)
    A.closeDocument(d.Name)
    print('PASS artwork first',first)
    return initial,changed
if __name__=='__main__':
    assert run(False)==run(True)
    print('PASS END')
