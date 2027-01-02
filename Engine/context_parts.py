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


def replacement_link(obj,path,delta):
    if not hasattr(obj,'OriginFile'):
        obj.addProperty('App::PropertyString','OriginFile','Component')
        obj.addProperty('App::PropertyVector','InsertionDelta','Component')
    obj.OriginFile=str(Path(path).resolve())
    obj.InsertionDelta=delta

def replace(obj,shape,path):
    if not getattr(obj,'InsertedSolid',False) or len(shape.Solids)!=1 or not shape.isValid():
        raise ValueError('Select an imported solid and a valid replacement')
    d=obj.Document
    delta=getattr(obj,'InsertionDelta',None)
    with M.transaction(d,'Update component',obj):
        pose=obj.Placement
        obj.Shape=shape
        if delta is None:
            obj.Placement=pose
            delta=pose.Base-shape.Placement.Base
        else:
            pose=obj.Placement
            pose.Base=pose.Base+delta
            obj.Placement=pose
        replacement_link(obj,path,delta)
        d.recompute()
        bad=[x.Label for x in obj.InListRecursive if 'Invalid' in x.State]
        if bad:raise ValueError('Broken references · '+', '.join(bad))

def insert(d,parts,delta,path=None):
    if not parts:raise ValueError('No visible solids • لا توجد أجسام ظاهرة')
    result=[]
    with M.transaction(d,'Insert parts'):
        for label,shape in parts:
            if shape.isNull() or not shape.isValid():raise ValueError('Invalid solid · '+label)
            obj=d.addObject('Part::Feature','Component')
            obj.addProperty('App::PropertyBool','InsertedSolid','Component')
            obj.InsertedSolid=True
            if path and len(parts)==1:replacement_link(obj,path,delta)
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
    path=W.QFileDialog.getOpenFileName(w,'Insert part','','Solid files (*.step *.stp *.STEP *.STP *.FCStd *.fcstd)')[0]
    if not path:return
    parts=read(path,w.d,w.visible_objects)
    if not parts:raise ValueError(w.t('No visible solids/لا توجد أجسام ظاهرة'))
    from feature_panel import PickPanel

    class Insert(PickPanel):
        def __init__(self):
            super().__init__(w)
            layout=self.setup('Insert part/إدراج قطعة')
            self.hint=w.t('Drag XYZ arrows • Shift rounds to mm • click a face to position the centre/اسحب الأسهم • Shift للتقريب • اضغط على وجه لوضع المركز')
            self.originalShape=Part.makeCompound([s for _,s in parts])
            self.fitOnce=True
            name=W.QLabel(Path(path).name+' · '+str(len(parts)))
            name.setWordWrap(True)
            layout.addWidget(name)
            layout.addWidget(W.QLabel(w.t('Independent solids · mm/أجسام مستقلة · مم')))
            self.fields=[]
            for axis in 'XYZ':
                field=w.spin(0)
                field.setPrefix(axis+'  ')
                field.valueChanged.connect(self.queue)
                layout.addWidget(field)
                self.fields.append(field)

        def delta(self):
            return A.Vector(*(f.value() for f in self.fields))

        def pick(self,name,point):
            if not name:return
            delta=A.Vector(*point)-self.originalShape.BoundBox.Center
            for f,n in zip(self.fields,delta):f.setValue(n)
            self.preview()

        def render(self):
            shape=self.originalShape.copy()
            shape.translate(self.delta())
            self.drawShape(shape,(1,.67,.35),.76)
            b=shape.BoundBox
            if self.fitOnce:
                limits=(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)
                if w.v.items:limits=tuple((min if i%2==0 else max)(n,w.v.bounds[i]) for i,n in enumerate(limits))
                w.v.r.ResetCamera(limits)
                self.fitOnce=False
            self.handles(b.Center,self.fields)
            for i,f in enumerate(self.fields):self.dimension(b.Center,'XYZ'[i],f,110,92-37*i)
            self.info.setText(f'{b.XLength:g} × {b.YLength:g} × {b.ZLength:g} mm')

        def commit(self):
            self.objects=insert(w.d,parts,self.delta(),path)
            self.accept()

    dlg=Insert()
    if dlg.exec():
        w.changed(dlg.objects[-1])
        w.v.view('iso')
