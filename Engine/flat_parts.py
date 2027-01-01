"""Extract through-cut paths from visible, constant-thickness solids."""
import json
import FreeCAD as A
import Part
import face_ops
import part_refs
from Core import flat_layout


def compensate(wire,distance):
    """Choose offset direction by enclosed area, independent of face orientation."""
    if not distance:return wire
    area=Part.Face(wire).Area
    for delta in (distance,-distance):
        try:
            result=wire.makeOffset2D(delta,join=2)
            if len(result.Wires)!=1:continue
            loop=result.Wires[0]
            if not loop.isClosed():continue
            face=Part.Face(loop)
            if face.isValid() and (face.Area-area)*distance>0:return loop
        except Part.OCCError:continue
    raise ValueError('Invalid kerf offset • راجع عرض القطع')

def profile(shape,label,t,kerf=0.,art_frame=None,marks=()):
    faces=shape.Faces
    for face in sorted(faces,key=lambda f:f.Area,reverse=True):
        if not isinstance(face.Surface,Part.Plane):continue
        if abs(face.Area*t-shape.Volume)>max(.0001,shape.Volume*1e-7):continue
        n=face.normalAt(0,0)
        if art_frame and n.dot(art_frame.Rotation.multVec(A.Vector(0,0,1)))<1-1e-8:continue
        # Require two end caps and only walls perpendicular to the stock.
        caps=[]
        for other in faces:
            surface=other.Surface
            if isinstance(surface,Part.Plane):
                dot=abs(other.normalAt(0,0).dot(n))
                if dot>1-1e-9:caps.append(other)
                elif dot>1e-8:break
            elif not isinstance(surface,Part.Cylinder) or abs(surface.Axis.dot(n))<1-1e-9:
                break
        else:
            if len(caps)!=2:continue
            if abs(abs((caps[0].CenterOfMass-caps[1].CenterOfMass).dot(n))-t)>1e-5:continue
            if not (caps[0].CenterOfMass-caps[1].CenterOfMass).cross(n).Length<1e-5:continue
            frame=(art_frame or face_ops.frame(face)).inverse()
            loops=[]
            outer=face.OuterWire
            for wire in sorted(face.Wires,key=lambda w:w.isSame(outer)):
                wire=compensate(wire,kerf/2 if wire.isSame(outer) else -kerf/2)
                pts=[]
                for p in wire.discretize(Deflection=.025):
                    q=frame.multVec(p)
                    if not pts or (q-pts[-1]).Length>1e-7:pts.append(q)
                if len(pts)<4 or (pts[0]-pts[-1]).Length>1e-5:
                    raise ValueError('Unclosed contour · '+label)
                loops.append([(p.x,p.y) for p in pts[:-1]])
            xs,ys=zip(*loops[-1])
            x,y=min(xs),min(ys)
            def local(paths):
                return [[(u-x,v-y) for u,v in loop] for loop in paths]
            return label,flat_layout.Contours(local(loops),local(marks)),max(xs)-x,max(ys)-y
    raise ValueError('Check thickness or non-through cut / راجع السمك والقطع النافذ · '+label)


def decorated(obj,t,kerf,result=None,delta=None):
    import artwork
    target,names=obj.ArtFace
    if 'Invalid' in target.State or len(target.Shape.Solids)!=1 or artwork.ours(target):
        raise ValueError('Use one artwork on a single plate • استخدم زخرفة واحدة على لوح واحد')
    _,frame=artwork.support(target,names[0])
    data=json.loads(obj.Design)
    if (frame.Rotation.multVec(A.Vector(0,0,1))-A.Vector(*data['normal'])).Length>1e-5:
        raise ValueError('Support face changed • وجه اللوح اتغير')
    # Recover nominal through geometry without interpreting pockets as engraving.
    marks=[pts for op,pts in artwork.paths(data) if op=='Engrave']
    cuts=[r for r in data['paths'] if r['op']=='Cut']
    shape=artwork.build(target,names[0],dict(data,paths=cuts)) if cuts else target.Shape
    if result is not None:
        # Restore only the volume removed by Artwork engraving. The joint
        # still owns its final silhouette, through slots and reliefs.
        stock=result.Shape
        if marks:
            pockets=shape.cut(obj.Shape)
            pockets.Placement=delta.multiply(pockets.Placement)
            stock=stock.fuse(pockets).removeSplitter()
            if len(stock.Solids)!=1 or not stock.isValid():
                raise ValueError('Check engraving against joint • راجع تداخل النقش والتعشيق')
        try:
            return profile(stock.Solids[0],result.Label,t,kerf,delta.multiply(frame),marks)
        except ValueError as e:
            raise ValueError('Check stock, through slots and engraving overlap • راجع السمك وعمق التعشيق وتداخل النقش · '+result.Label) from e
    return profile(shape.Solids[0],obj.Label,t,kerf,frame,marks)

def vector_plate(obj,t,kerf,extra=()):
    """The panel sketch is already in manufacturing coordinates."""
    import vector_panels as panels
    s=obj.VectorProfile
    data=json.loads(s.VectorData)
    poly=panels.V.outline(s.VectorData)
    if (s.VectorFace or obj.VectorCut or poly.geom_type!='Polygon' or
        abs(obj.Depth.Value-t)>1e-5 or len(obj.Shape.Solids)!=1 or
        abs(obj.Shape.Volume-poly.area*t)>max(.0001,poly.area*t*1e-7)):
        raise ValueError('Check panel profile and stock • راجع محيط وسمك اللوح · '+obj.Label)
    if kerf:
        padded=poly.buffer(kerf/2,join_style='mitre')
        if (padded.is_empty or not padded.is_valid or padded.geom_type!='Polygon'
                or len(padded.interiors)!=len(poly.interiors)):
            raise ValueError('Kerf changes contours • التعويض غيّر المحيطات · '+obj.Label)
        poly=padded
    x,y,u,v=poly.bounds
    def local(points):return [(a-x,b-y) for a,b in points]
    loops=[local(r.coords[:-1]) for r in (*poly.interiors,poly.exterior)]
    marks=[local(m) for m in (*panels.scores(data),*extra)]
    return obj.Label,flat_layout.Contours(loops,marks),u-x,v-y

def extract(objects,thickness,kerf=0.):
    import artwork
    import vector_panels
    if kerf<0:raise ValueError('Negative kerf')
    from panel_review import detached
    objects=list(objects)
    scores,owners=detached(objects)
    parts=[]
    for obj in objects:
        if 'Invalid' in obj.State:raise ValueError(obj.Label)
        if obj.Name in owners:continue
        extra=scores.get(obj.Name,())
        # Rigid placement alone does not alter manufacturing coordinates.
        obj=part_refs.original(obj)
        source,delta,joints=part_refs.trace(obj)
        if joints and artwork.ours(source):
            parts.append(decorated(source,thickness,kerf,obj,delta))
            continue
        if joints and (marked:=part_refs.scores(obj)):
            parts.append(profile(obj.Shape.Solids[0],obj.Label,thickness,kerf,*marked))
            continue
        if artwork.ours(obj):
            parts.append(decorated(obj,thickness,kerf))
            continue
        if vector_panels.V.feature(obj) and (extra or hasattr(obj.VectorProfile,'PlaneOffset')):
            parts.append(vector_plate(obj,thickness,kerf,extra))
            continue
        solids=obj.Shape.Solids
        for i,solid in enumerate(solids):
            name=obj.Label+(' #'+str(i+1) if len(solids)>1 else '')
            parts.append(profile(solid,name,thickness,kerf))
    if not parts:raise ValueError('No solid parts • لا توجد أجسام')
    return parts
