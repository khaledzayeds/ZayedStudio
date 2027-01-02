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
        elif getattr(o,'LapSource',None):
            src=o.LapSource.LapParts[o.Side]
            joints+=1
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

def sketch_pose(sketch):
    """Return the displayed owner and local-to-world frame, without moving the driver.

    A single downstream placement replaces its source in the viewport. An
    instance or a pattern with several outputs leaves the sketch on its master.
    Follow only the moving side of a mate, never the fixed guide.
    """
    import model as M
    body=M.owner(sketch)
    owner=body or sketch
    frame=sketch.Placement
    if body:
        frame=body.Placement.multiply(frame)
    seen=set()
    while owner.Name not in seen:
        seen.add(owner.Name)
        sources=[owner]
        if owner.TypeId==M.BODY and owner.Tip:sources.append(owner.Tip)
        next_steps={}
        for src in sources:
            for child in src.InList:
                if child.Name in seen:continue
                mate=getattr(child,'MatePart',None)
                if (getattr(child,'MoveSource',None)==src or (mate and mate[0]==src)
                        or (getattr(child,'PatternKind',None)=='Move'
                            and not child.Keep and child.Source==src)):
                    next_steps[child.Name]=(child,src)
                elif getattr(child,'Section',None) and src in (child.Section,getattr(child,'Target',None)):
                    # A linked pad/cut is already built in its input coordinates.
                    next_steps[child.Name]=(child,None)
        if len(next_steps)!=1:break
        owner,src=next(iter(next_steps.values()))
        if src:
            delta=owner.Shape.Placement.multiply(src.Shape.Placement.inverse())
            frame=delta.multiply(frame)
    return owner,frame

def sketch_frame(sketch):
    return sketch_pose(sketch)[1]
