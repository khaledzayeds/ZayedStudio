import FreeCAD as A,Part
from sweep_paths import refine,project,triangles,blocked
V=A.Vector
plate=Part.makeBox(30,20,3).cut(Part.makeBox(6,4,5,V(12,8,-1)))
peg=Part.makeBox(6,4,20,V(12,8,-8))
def path(a,b,axis=2):
    return blocked(project(triangles(a),axis),project(triangles(b),axis))
assert not path(peg,plate)
assert not path(plate,peg)
assert path(peg,plate,0) and path(peg,plate,1)
assert list(refine({'plate':plate,'peg':peg}))[-1][1]==('peg','+Z')
shim=Part.makeBox(.01,4,.01,V(12,8,73))
assert path(peg,shim) and not path(shim,peg)
jam=Part.makeBox(8,6,20,V(11,7,-8))
conflicts={}
assert all(d=='?' for n,d in list(refine({'plate':plate,'jam':jam},conflicts))[-1])
assert len(conflicts)==12
assert peg.BoundBox.ZMin==-8
print('PASS END')
