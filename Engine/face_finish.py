"""Native shell and draft with a temporary document for isolated preview."""
import FreeCAD as A,Part
import model as M
import edge_finish as E

KINDS={'Shell':M.FACE_OPS[0],'Draft':M.FACE_OPS[1]}
def neutral(src):
    return ['Face%d'%i for i,f in enumerate(src.Shape.Faces,1) if isinstance(f.Surface,Part.Plane)]

def make(src,kind,faces,size,plane,reverse,edit=None):
    if not faces or not size>0:raise ValueError('Choose faces and size • حدد الأوجه والمقاس')
    if kind=='Draft' and (size>=89 or plane not in neutral(src) or plane in faces):
        raise ValueError('Use a different neutral plane and angle below 89° • اختار مرجع مختلف وزاوية أقل من 89°')
    b=M.owner(src)
    o=edit or b.newObject(KINDS[kind],kind)
    o.Base=(src,list(faces))
    if kind=='Shell':
        o.Value=size
        o.Join='Intersection'
        o.Reversed=not reverse
    else:
        o.NeutralPlane=(src,[plane])
        o.Angle=size
        o.Reversed=reverse
    if edit is None:
        b.Tip=o
        src.Visibility=False
        o.Visibility=True
    src.Document.recompute()
    M.check(b)
    if o.Shape.isNull() or not o.Shape.isValid() or len(o.Shape.Solids)!=1:
        raise ValueError('Invalid result • راجع المقاس والأوجه')
    return o

def preview(src,*args):
    d=A.newDocument('FacePreview')
    try:
        body=d.addObject(M.BODY,'Body')
        copy=body.newObject('PartDesign::Feature','Stock')
        copy.Shape=src.Shape.copy()
        body.Tip=copy
        d.recompute()
        return make(copy,*args).Shape.copy()
    finally:
        A.closeDocument(d.Name)
        A.setActiveDocument(src.Document.Name)

def apply(src,kind,faces,size,plane=None,reverse=False,edit=None):
    b=M.owner(src)
    tip=E.source(src.Document,b)
    if (not edit and tip!=src) or (edit and (edit.Base[0]!=src or edit.TypeId!=KINDS[kind])):
        raise ValueError('Check source • راجع الجسم')
    args=kind,faces,size,plane,reverse
    trial=preview(src,*args)
    with M.transaction(src.Document,kind):
        obj=make(src,*args,edit=edit)
        if abs(obj.Shape.Volume-trial.Volume)>max(.0001,trial.Volume*1e-7):
            raise ValueError('Preview mismatch • راجع المعاينة')
    return obj
