"""Extract through-cut paths from visible, constant-thickness solids."""
import FreeCAD as A
import Part
import face_ops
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

def profile(shape,label,t,kerf=0.):
    faces=shape.Faces
    for face in sorted(faces,key=lambda f:f.Area,reverse=True):
        if not isinstance(face.Surface,Part.Plane):continue
        if abs(face.Area*t-shape.Volume)>max(.0001,shape.Volume*1e-7):continue
        n=face.normalAt(0,0)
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
            frame=face_ops.frame(face).inverse()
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
            return label,[[(u-x,v-y) for u,v in loop] for loop in loops],max(xs)-x,max(ys)-y
    raise ValueError('Check thickness or non-through cut / راجع السمك والقطع النافذ · '+label)


def extract(objects,thickness,kerf=0.):
    if kerf<0:raise ValueError('Negative kerf')
    parts=[]
    for obj in objects:
        if 'Invalid' in obj.State:raise ValueError(obj.Label)
        solids=obj.Shape.Solids
        for i,solid in enumerate(solids):
            name=obj.Label+(' #'+str(i+1) if len(solids)>1 else '')
            parts.append(profile(solid,name,thickness,kerf))
    if not parts:raise ValueError('No solid parts • لا توجد أجسام')
    return parts
