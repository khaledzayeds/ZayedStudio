"""Snap targets in the active sketch's local XY frame."""
import math
import Part
from FreeCAD import Vector as V

def xy(p):return (p.x,p.y)

def candidates(geometry,tip):
    hits=[];edges=[]
    for g in geometry:
        if not isinstance(g,(Part.LineSegment,Part.Circle,Part.ArcOfCircle)):continue
        edge=g.toShape()
        for other in edges:
            if edge.BoundBox.intersect(other.BoundBox):
                hits.extend((xy(v.Point),'Intersection/تقاطع') for v in edge.section(other).Vertexes)
        edges.append(edge)
        if not isinstance(g,Part.Circle):
            hits.append((xy(g.value((g.FirstParameter+g.LastParameter)/2)),'Midpoint/منتصف'))
        if isinstance(g,Part.LineSegment):
            if tip:
                p=V(*tip,0)
                u=g.EndPoint-g.StartPoint
                t=u.dot(p-g.StartPoint)/u.dot(u)
                q=g.StartPoint+u*t
                if 0<=t<=1 and (p-q).Length>1e-6:hits.append((xy(q),'Perpendicular/عمودي'))
        else:
            c=g.Location
            hits.append((xy(c),'Center/مركز'))
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                q=c+V(dx,dy,0)*g.Radius
                if isinstance(g,Part.Circle) or edge.distToShape(Part.Vertex(q))[0]<1e-6:
                    hits.append((xy(q),'Quadrant/ربع الدائرة'))
            if not tip:continue
            p=V(*tip,0)-c
            r=g.Radius;d2=p.dot(p)
            if d2<=r*r:continue
            for sign in (-1,1):
                q=c+p*(r*r/d2)+V(-p.y,p.x,0)*(sign*r*math.sqrt(d2-r*r)/d2)
                if edge.distToShape(Part.Vertex(q))[0]<1e-6:hits.append((xy(q),'Tangent/تماس'))
    return hits
