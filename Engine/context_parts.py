"""Independent file insertion and live references across PartDesign bodies."""
from pathlib import Path
import FreeCAD as A
import Part
import model as M

BINDER='PartDesign::SubShapeBinder'


def project(obj,key):
    d=obj.Document
    face=obj.Shape.getElement(key)
    if not isinstance(face.Surface,Part.Plane):
        raise ValueError('Select a planar face • اختار وجه مستوٍ')
    with M.transaction(d,'Convert face'):
        body=d.addObject(M.BODY,'Body')
        body.Label='Body '+str(len(M.bodies(d)))
        ref=body.newObject(BINDER,'FaceReference')
        ref.Label='Reference · '+obj.Label+' · '+key
        ref.Support=[(obj,[key])]
        d.recompute()
        if len(ref.Shape.Faces)!=1:raise ValueError('Invalid support')
        sketch=body.newObject(M.SK,'Sketch')
        sketch.Label='Converted · '+obj.Label
        sketch.AttachmentSupport=[(ref,['Face1'])]
        sketch.MapMode='FlatFace'
        d.recompute()
        sketch.addExternal(ref.Name,'Face1',True,False)
        ref.Visibility=False
        d.recompute()
        if ('Invalid' in sketch.State or len(sketch.Shape.Wires)!=len(face.Wires)
                or any(not wire.isClosed() for wire in sketch.Shape.Wires)):
            raise ValueError('Incomplete projection • الإسقاط غير مكتمل')
        body.Visibility=sketch.Visibility=True
    return sketch


def read(path,d,visible):
    path=Path(path).resolve()
    if path.suffix.lower() in ('.step','.stp'):
        return [(path.stem,solid) for solid in Part.read(str(path)).Solids]
    if path.suffix.lower()!='.fcstd':
        raise ValueError('STEP or FCStd required')
    src=next((o for o in A.listDocuments().values() if o.FileName and Path(o.FileName).resolve()==path),None)
    if src==d:raise ValueError('Choose another document • اختار ملف تاني')
    opened=src is None
    previous=A.ActiveDocument
    try:
        if opened:src=A.openDocument(str(path))
        return [(obj.Label,solid) for obj in visible(src) for solid in obj.Shape.Solids]
    finally:
        if opened and src:A.closeDocument(src.Name)
        if previous:A.setActiveDocument(previous.Name)


def insert(d,parts,delta):
    if not parts:raise ValueError('No visible solids • لا توجد أجسام ظاهرة')
    result=[]
    with M.transaction(d,'Insert parts'):
        for label,shape in parts:
            if shape.isNull() or not shape.isValid():raise ValueError('Invalid solid · '+label)
            obj=d.addObject('Part::Feature','Component')
            obj.addProperty('App::PropertyBool','InsertedSolid','Component')
            obj.InsertedSolid=True
            obj.Label=label+' · '+obj.Name
            obj.Shape=shape
            pose=obj.Placement
            pose.Base=pose.Base+delta
            obj.Placement=pose
            result.append(obj)
        d.recompute()
    return result


def convert(w):
    if not w.face:raise ValueError(w.t('Pick a planar face/اختار وجه مستوٍ'))
    obj,key=w.face
    sketch=project(w.d.getObject(obj),key)
    w.changed(sketch)
    w.editSketch()
    w.statusBar().showMessage(w.t('Linked outline · edit the source or add sketch geometry/حدود مرتبطة · عدّل المصدر أو أضف عناصر للرسم'),7000)


def load(w):
    from PySide6 import QtWidgets as W
    import workspace_ui
    path=W.QFileDialog.getOpenFileName(w,'Insert part','','Solid files (*.step *.stp *.STEP *.STP *.FCStd *.fcstd)')[0]
    if not path:return
    parts=read(path,w.d,w.visible_objects)
    if not parts:raise ValueError(w.t('No visible solids/لا توجد أجسام ظاهرة'))
    dlg=W.QDialog(w)
    dlg.setWindowTitle(w.t('Insert part/إدراج قطعة'))
    layout=workspace_ui.tool_layout(dlg,'Move')
    layout.addWidget(W.QLabel(Path(path).name+' · '+str(len(parts))))
    layout.addWidget(W.QLabel(w.t('Independent solids · offset in mm/أجسام مستقلة · الإزاحة مم')))
    fields=[]
    for axis in 'XYZ':
        field=w.spin(0)
        field.setPrefix(axis+'  ')
        layout.addWidget(field)
        fields.append(field)
    w.button(layout,'Insert/إدراج',dlg.accept,'action')
    w.button(layout,'Cancel/إلغاء',dlg.reject)
    try:
        if dlg.exec():
            objs=insert(w.d,parts,A.Vector(*(f.value() for f in fields)))
            w.changed(objs[-1])
            w.v.view('iso')
    finally:dlg.deleteLater()
