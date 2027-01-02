"""Read-only acceptance of the generated assembly, plus an unsaved joint edit."""
import sys
import FreeCAD as A, Part, smart_joint, component_motion, model, flat_parts
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'P1'/'vector_deps'))
import ezdxf

def check(path):
    d=A.openDocument(str(path.resolve()))
    try:
        d.recompute()
        joints=[o for o in d.Objects if hasattr(o,'TabEdge')]
        assert len(joints)==8
        outputs=[o for o in d.Objects if hasattr(o,'JointSource') and o.Visibility
                 and not any(hasattr(child,'TabEdge') for child in o.InList)]
        assert len(outputs)==7
        assert all(len(o.Shape.Solids)==1 and o.Shape.isValid() for o in outputs)
        j=joints[-1]
        assert abs(j.Width-8)<1e-6
        before=[o.Shape.Volume for o in outputs]
        j.Width=9
        d.recompute()
        assert not any('Invalid' in o.State for o in d.Objects)
        changes=sorted(round(o.Shape.Volume-v,4) for o,v in zip(outputs,before))
        print('Volume changes',changes)
        assert changes==[-18.6,0.,0.,0.,0.,0.,18.]
        assert len(flat_parts.extract(outputs,3))==7
        j.Width=8
        d.recompute()
        assert all(abs(o.Shape.Volume-v)<1e-5 for o,v in zip(outputs,before))
    finally:A.closeDocument(d.Name)
    paths=list(ezdxf.readfile(path.with_suffix('.dxf')).modelspace().query('LWPOLYLINE'))
    slots=[]
    for loop in paths:
        assert loop.closed and loop.dxf.layer=='CUT'
        xy=loop.get_points('xy')
        size=sorted(round(max(axis)-min(axis),4) for axis in zip(*xy))
        if size==[3.1,8.1]:slots.append(loop)
    assert len(paths)==27 and len(slots)==16,(len(paths),len(slots))
    print('PASS END')

if __name__=='__main__':check(Path(sys.argv[1]))
