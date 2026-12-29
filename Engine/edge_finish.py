"""Native edge treatments. Use LinkSub for persistent FreeCAD references."""
import math
import model as M
import wood,wood_bend

def prop(kind):
    return {'Fillet':'Radius','Chamfer':'Size'}[kind]

def source(d,body=None):
    bodies=[body] if body else M.bodies(d)
    if len(bodies)!=1 or not M.features(bodies[0]):
        raise ValueError('Extrude a part first • اعمل بثق لقطعة الأول')
    obj=M.features(bodies[0])[-1]
    if wood.base(obj) or wood_bend.feature(d):
        raise ValueError('Use a regular Part extrusion • استخدم بثق عادي في ملف قطعة')
    return obj

def preview(src,kind,names,size):
    if not names or len(names)!=len(set(names)) or not math.isfinite(size) or size<=0:
        raise ValueError('Select edges and a positive size • اختار الحواف ومقاس موجب')
    shape=src.Shape
    edges=[shape.getElement(n) for n in names]
    try:
        result=(shape.makeFillet if kind=='Fillet' else shape.makeChamfer)(size,edges)
        if result.isNull() or not result.isValid() or len(result.Solids)!=1 or abs(result.Volume-shape.Volume)<1e-8:
            raise ValueError()
        return result
    except Exception as exc:
        raise ValueError('Check size and edges • راجع المقاس والحواف المختارة') from exc

def apply(src,kind,names,size,edit=None):
    d=src.Document
    tip=source(d,M.owner(src))
    if (edit is None and tip!=src) or (edit is not None and (edit.TypeId!='PartDesign::'+kind or edit.Base[0]!=src)):
        raise ValueError('Check source • راجع ترتيب العمليات')
    trial=preview(src,kind,names,size)
    body=M.owner(src)
    with M.transaction(d,kind):
        o=edit if edit is not None else body.newObject('PartDesign::'+kind,kind)
        o.Base=(src,list(names))
        setattr(o,prop(kind),size)
        if edit is None:
            body.Tip=o
            src.Visibility=False
            o.Visibility=True
        d.recompute()
        M.check(body)
        if abs(o.Shape.Volume-trial.Volume)>max(.0001,trial.Volume*1e-7):
            raise ValueError('Preview mismatch • النتيجة مختلفة عن المعاينة')
        seq=M.features(body)
        for a,f in zip(seq,seq[1:]):
            if f.TypeId==M.CUT and f.Shape.Volume>=a.Shape.Volume-1e-7:
                raise ValueError('Cut missed • القطع خارج الجسم')
    return o
