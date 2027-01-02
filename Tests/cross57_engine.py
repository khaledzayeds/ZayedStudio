import FreeCAD as A, Part, context_parts as CP,assembly_ops as O,smart_joint as J
import body_ops,flat_parts
from pathlib import Path
V=A.Vector
d=A.newDocument()
d.UndoMode=1
a,b=CP.insert(d,[('A',Part.makeBox(100,3,40)),('B',Part.makeBox(3,60,40,V(40,-25,0)))],V())
lap=O.lap([a,b])
assert body_ops.operands(d)=={a.Name,b.Name}
parts=[d.LapResult,d.LapResult001]
assert abs(parts[0].Shape.Volume-11820)<1e-6
assert abs(parts[1].Shape.Volume-7020)<1e-6
assert len(flat_parts.extract(parts,3,0))==2
O.lap([a,b],2,.2,True,lap)
assert abs(parts[0].Shape.Volume-11808)<1e-6
d.undo()
assert abs(d.LapResult.Shape.Volume-11820)<1e-6
p=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(p)
A.closeDocument(d.Name)
d=A.openDocument(p)
d.CrossLap.touch()
d.recompute()
assert len(flat_parts.extract([d.LapResult,d.LapResult001],3,0))==2
x,y=CP.insert(d,[('Floor',Part.makeBox(100,60,3)),('Wall',Part.makeBox(80,3,35,V(10,20,3)))],V())
contacts=list(J.contacts([x,y]))
assert len(contacts)==1,contacts
tab,slot=contacts[0]
shapes=J.build(tab,slot,J.DEFAULTS)
assert abs(shapes[0].Volume-8670)<1e-6
for mode,depth in ((3,0.),(5,1.5)):
    shapes=J.build(tab,slot,dict(J.DEFAULTS,Fastener=mode,Depth=depth))
    assert abs(shapes[0].Volume-(8760 if mode==3 else 8535))<1e-5
    assert shapes[0].common(shapes[1]).Volume<1e-6
x,y=CP.insert(d,[('A',Part.makeBox(100,40,3)),('B',Part.makeBox(100,40,3,V(0,40,0)))],V())
tab,slot=next(J.contacts([x,y]))
a,b=J.build(tab,slot,dict(J.DEFAULTS,Fastener=4,Depth=9.,Clearance=.1))
assert abs(a.Volume-12931.5)<1e-6,a.Volume
assert a.common(b).Volume<1e-6
assert len(a.Solids)==len(b.Solids)==1
a,b,c=CP.insert(d,[('Floor',Part.makeBox(100,60,3)),('Wall1',Part.makeBox(80,3,35,V(10,20,3))),
                   ('Wall2',Part.makeBox(80,3,35,V(10,40,3)))],V())
pairs=list(J.contacts([a,b,c]))
assert len(pairs)==2
shapes=J.batch(pairs,J.DEFAULTS)
assert len(shapes)==3 and abs(shapes[-1].Volume-17460)<1e-6
before=len(d.Objects)
j=J.batch(pairs,J.DEFAULTS,True)
assert abs(j.Shape.Solids[1].Volume-17460)<1e-6
d.undo()
assert len(d.Objects)==before
print('PASS batch and one undo')
print('PASS END')
