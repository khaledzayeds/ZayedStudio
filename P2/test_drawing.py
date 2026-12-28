import model as m
from math import pi
d=m.App.newDocument()
s=m.sketch(d)
V=m.V
for a,b in [(V(),V(120,0,0)),(V(120,0,0),V(120,80,0)),(V(120,80,0),V(0,80,0)),(V(0,80,0),V())]:
    s.addGeometry(m.Part.LineSegment(a,b),False)
for i in range(4):
    s.addConstraint(m.Sketcher.Constraint('Coincident',i,2,(i+1)%4,1))
    s.addConstraint(m.Sketcher.Constraint('Vertical' if i%2 else 'Horizontal',i))
s.addConstraint(m.Sketcher.Constraint('Coincident',0,1,-1,1))
d.recompute()
print(list(m.dimensions(s)),flush=True)
p=m.solid(s,False,10)
m.resize(s,-2,140)
m.resize(s,-3,95)
assert abs(p.Shape.Volume-140*95*10)<1e-6
c=m.sketch(d,face=m.topface(p))
c.addGeometry(m.Part.Circle(V(60,40,0),V(0,0,1),6),False)
d.recompute()
print(list(m.dimensions(c)))
cut=m.solid(c,True,5,False,True)
m.resize(c,-2,16)
assert abs(cut.Shape.Volume-(140*95-64*pi)*10)<1e-5
print('PASS manual sketch, resizing, through cut')
