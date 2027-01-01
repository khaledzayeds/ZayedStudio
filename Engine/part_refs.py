"""Trace one physical panel through rigid placements and tab/slot outputs."""
import FreeCAD as A

def mobile(o):
    if getattr(o,'MatePart',None):return o.MatePart[0]
    if getattr(o,'MoveSource',None):return o.MoveSource
    if getattr(o,'PatternKind','') in ('Move','Instance') and not getattr(o,'Keep',False):
        src=o.Source
        if src.TypeId=='PartDesign::Body':return src.Tip
        return src

def original(o):
    while (source:=mobile(o)) is not None:o=source
    return o

def trace(o):
    """Return source, transformation from source to assembly, and joint count."""
    delta=A.Placement()
    joints=0
    while True:
        src=mobile(o)
        if src:
            delta=delta.multiply(o.Shape.Placement.multiply(src.Shape.Placement.inverse()))
        elif getattr(o,'JointSource',None) and o.Side in (0,1):
            src=(o.JointSource.TabEdge,o.JointSource.SlotFace)[o.Side][0]
            if o.Side==0:
                import smart_joint as J
                shift=J.seating(*J.refs(o.JointSource),J.settings(o.JointSource))
                delta=delta.multiply(A.Placement(shift,A.Rotation()))
            joints+=1
        else:return o,delta,joints
        o=src

def scores(o):
    import vector_panels
    src,delta,_=trace(o)
    marked=vector_panels.marked_face(src)
    if marked:return delta.multiply(marked[0]),marked[1]
