"""Sketch contours, parameters and feature removal."""
import FreeCAD as A, Part, Sketcher
import model as M
V=A.Vector
C=Sketcher.Constraint

def problems(s):
    edges=s.Shape.Edges
    ends=[v.Point for e in edges if not e.isClosed() for v in e.Vertexes]
    near=lambda p,q:(p-q).Length<1e-6
    bad=[p for p in ends if sum(near(p,q) for q in ends)!=2]
    for i,e in enumerate(edges):
        for h in edges[:i]:
            if not h.BoundBox.intersect(e.BoundBox):continue
            def tip(edge,p):
                return not edge.isClosed() and any(near(v.Point,p) for v in edge.Vertexes)
            for v in e.section(h).Vertexes:
                if not (tip(e,v.Point) and tip(h,v.Point)):bad.append(v.Point)
            if e.common(h).Length>1e-6:bad.extend(v.Point for v in e.Vertexes)
    return bad

def region(s):
    wires=s.Shape.Wires
    if not wires or any(not w.isClosed() for w in wires) or problems(s):
        raise ValueError('Open or crossing profiles • راجع النهايات والتقاطعات')
    face=Part.makeFace(wires,'Part::FaceMakerBullseye')
    if not face.isValid() or not face.Faces:raise ValueError('Invalid contour • راجع حدود الرسم')
    return face

def append(s,mode,a,b):
    x,y=a;u,v=b
    n=s.GeometryCount
    names={c.Name for c in s.Constraints}
    def dim(name,*args):
        label=name
        j=2
        while label in names:
            label=name+str(j);j+=1
        s.renameConstraint(s.addConstraint(C(*args)),label)
    if mode=='Circle':
        r=(V(x,y,0)-V(u,v,0)).Length
        s.addGeometry(Part.Circle(V(x,y,0),V(0,0,1),r),False)
        dim('CenterX','DistanceX',n,3,float(x))
        dim('CenterY','DistanceY',n,3,float(y))
        dim('Diameter','Diameter',n,2*r)
    else:
        x0,y0=min(x,u),min(y,v)
        pts=[V(i,j,0) for i,j in [(x0,y0),(max(x,u),y0),(max(x,u),max(y,v)),(x0,max(y,v))]]
        for i in range(4):s.addGeometry(Part.LineSegment(pts[i],pts[(i+1)%4]),False)
        for i in range(4):
            s.addConstraint(C('Coincident',n+i,2,n+(i+1)%4,1))
            s.addConstraint(C('Horizontal' if i%2==0 else 'Vertical',n+i))
        dim('Width','Distance',n,float(abs(x-u)))
        dim('Height','Distance',n+1,float(abs(y-v)))
        dim('X','DistanceX',n,1,float(x0))
        dim('Y','DistanceY',n,1,float(y0))

def dependents(root):
    result=[];seen=set()
    def visit(o):
        if o.Name in seen:return
        seen.add(o.Name)
        for other in o.InList:
            if other.TypeId!=M.BODY:visit(other)
        b=M.owner(o)
        if b and o.TypeId in M.SOLIDS:
            for other in M.features(b)[M.features(b).index(o)+1:]:visit(other)
            for other in b.InList:visit(other)
        result.append(o)
    visit(root)
    return result

def remove(items):
    d=items[-1].Document
    art_sources={o.ArtFace[0].Name for o in items if hasattr(o,'ArtFace')}
    art_sources.update(o.VectorProfile.VectorFace[0].Name for o in items
                       if getattr(o,'VectorProfile',None) and o.VectorProfile.VectorFace)
    bodies={b.Name for o in items if (b:=M.owner(o))}
    restore={x.Name for o in items for x in o.OutList if hasattr(x,'Shape')}
    with M.transaction(d,'Delete'):
        for o in items:d.removeObject(o.Name)
        for name in restore:
            obj=d.getObject(name)
            if obj and (name in art_sources or not M.owner(obj)):obj.Visibility=True
        for name in art_sources:
            obj=d.getObject(name)
            if obj:obj.Visibility=True
        for name in bodies:
            b=d.getObject(name)
            features=M.features(b)
            b.Tip=features[-1] if features else None
            for obj in b.Group:
                if obj.TypeId in M.SOLIDS:obj.Visibility=obj==b.Tip
                elif obj.TypeId==M.SK and obj.Name in restore:obj.Visibility=True
        d.recompute()
        for name in bodies:M.check(d.getObject(name))
