"""Resolve legacy detached score geometry in panel coordinates without editing the source."""
import FreeCAD as A
import Part
import vector_sketch as V
import part_refs

def panel(o):
    src,delta,joints=part_refs.trace(o)
    if joints:return
    if not V.feature(src) or src.VectorCut or src.VectorProfile.VectorFace:return
    s=src.VectorProfile
    poly=V.outline(s.VectorData)
    if poly.geom_type!='Polygon':return
    frame=delta.multiply(src.Placement).multiply(V.frame(s))
    return poly,frame,src.Depth.Value

def detached(objects):
    rows=[o for o in objects if getattr(o,'LaserOperation','')=='Score']
    if not rows:return {},{}
    from shapely.geometry import LineString
    candidates=[]
    for o in objects:
        spec=panel(o)
        if spec:
            poly,f,t=spec
            # Same boundary tolerance as the vector sketch score validator.
            candidates.append((o,poly.buffer(.05),f.inverse(),t))
    scores={}
    owners={}
    for row in rows:
        wires=row.Shape.Wires
        if not wires or sum(len(w.Edges) for w in wires)!=len(row.Shape.Edges):
            raise ValueError('Check score wires · '+row.Label)
        paths=[w.discretize(Deflection=.01) for w in wires]
        matches=[]
        for obj,poly,inv,t in candidates:
            if abs(inv.multVec(paths[0][0]).z-t)>.05:continue
            mapped=[[inv.multVec(p) for p in path] for path in paths]
            if any(abs(p.z-t)>.05 for path in mapped for p in path):continue
            xy=[[(p.x,p.y) for p in path] for path in mapped]
            if all(poly.covers(LineString(path)) for path in xy):
                matches.append((obj,xy))
        if len(matches)!=1:raise ValueError('Check score alignment · راجع موضع التحزيز · '+row.Label)
        obj,xy=matches[0]
        if part_refs.scores(obj):raise ValueError('Duplicate score sources · '+obj.Label)
        owners[row.Name]=obj.Name
        scores.setdefault(obj.Name,[]).extend(xy)
    return scores,owners
