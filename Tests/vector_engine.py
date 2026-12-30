"""Known-area SVG / DXF fixtures with holes, placement, linked edits and rollback."""
import FreeCAD as A,Part
import math,json
from pathlib import Path
import vector_sketch as V, model as M, foundation as F
from Core import vector_art
import ezdxf
import numpy as np
import vector_display

def display(o):
    data=vector_display.cached(o)
    assert data is not None and vector_display.cached(o) is data
    points,cells=map(np.asarray,data)
    a,b,c=points[cells].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1).sum()/2
    volume=(a*np.cross(b,c)).sum()/6
    assert math.isclose(volume,o.Shape.Volume,rel_tol=1e-7),(volume,o.Shape.Volume)
    assert math.isclose(area,o.Shape.Area,rel_tol=1e-7)

root=Path(__file__).parent
svg=root/'Outline.svg'
svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="40mm" height="20mm" viewBox="0 0 40 20"><path d="M0 0H40V20H0Z M10 5H30V15H10Z M12 6H14V8H12Z M0 1L3 3"/></svg>')
dxf=root/'Outline.dxf'
doc=ezdxf.new(units=4)
for x,y,w,h in [(0,0,40,20),(10,5,20,10),(12,6,2,2)]:
    doc.modelspace().add_lwpolyline([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],close=True)
doc.saveas(dxf)
def volume(o,value):
    assert o.Shape.isValid() and math.isclose(o.Shape.Volume,value,rel_tol=1e-6),(o.Shape.Volume,value)
for file in (svg,dxf):
    data=vector_art.read(file,True)
    ps=V.classify(data)
    assert len(ps)==3 and V.outside(ps)=={0}
    data.update(selected=list(ps),angle=30,x=2,y=-4)
    d=A.newDocument()
    d.UndoMode=1
    s=V.save(d,data,'XZ')
    op=V.apply(s,False,3)
    volume(op,604*3)
    display(op)
    assert len(op.Shape.Solids)==2
    V.apply(s,False,3,edit=op,largest=True)
    volume(op,600*3)
    display(op)
    V.apply(s,False,3,edit=op)
    volume(op,604*3)
    V.save(d,dict(data,selected=[0],width=80),edit=s)
    volume(op,1600*3)
    d.undo();volume(op,604*3)
    V.apply(s,False,5,edit=op)
    volume(op,604*5)
    path=str(root/'Linked.FCStd')
    d.saveAs(path)
    A.closeDocument(d.Name)
    d=A.openDocument(path)
    volume(d.VectorExtrude,604*5)
    A.closeDocument(d.Name)
    d=A.newDocument()
    d.UndoMode=1
    sk=M.sketch(d);M.profile(sk,'box',(100,80))
    pad=M.solid(sk,False,6)
    s=V.save(d,data,support=M.topface(pad))
    assert abs(s.Shape.BoundBox.ZMin-6)<1e-6
    op=V.apply(s,True,2,True)
    volume(op,(8000-604)*6)
    assert (op.Shape.BoundBox.Center-pad.Shape.BoundBox.Center).Length<1e-6
    display(op)
    V.apply(s,True,6,True,op,True)
    volume(op,(8000-800)*6)
    display(op)
    V.apply(s,True,6,True,op)
    volume(op,(8000-604)*6)
    try:V.save(d,dict(data,x=500),edit=s)
    except ValueError:pass
    else:raise AssertionError('Off-board edit should roll back')
    volume(op,(8000-604)*6)
    assert json.loads(s.VectorData)['x']==2
    V.apply(s,True,2,False,op)
    assert vector_display.cached(op) is None
    volume(op,8000*6-604*2)
    F.remove(F.dependents(op))
    assert pad.Visibility and s.Visibility
    d.undo()
    volume(d.VectorCut,8000*6-604*2)
    print('PASS',file.name,flush=True)
    A.closeDocument(d.Name)
svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0C10 20 30 20 40 0Q20 -10 0 0Z"/></svg>')
data=vector_art.read(svg,True)
assert [len(seg) for seg in data['paths'][0]['segments']]==[3,3]
assert len(V.classify(data))==1
print('PASS END')
