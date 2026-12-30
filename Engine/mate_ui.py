from PySide6 import QtWidgets as W,QtCore as C
import Part,FreeCAD as A
from feature_panel import PickPanel
import face_mate as F, model as M

def choices(w,axis=False):
    return [o for o in w.visible_objects(w.d) if o.TypeId!=M.SK and not hasattr(o,'VectorData')
            and len(o.Shape.Solids)==1 and any(isinstance(f.Surface,Part.Cylinder if axis else Part.Plane) for f in o.Shape.Faces)]

class Editor(PickPanel):
    def __init__(self,w,objects,edit,axis=False):
        super().__init__(w)
        self.w=w
        self.editName=edit.Name if edit else None
        t=w.t
        self.axis=axis
        lay=self.setup('Concentric mate/توحيد المحاور' if axis else 'Face mate/تركيب وجهين')
        self.hint=t('Pick the fixed face, then the moving face  ·  Edit values on the model/اختار الوجه الثابت ثم المتحرك  •  عدّل المقاس على المجسم')
        self.parts=[];self.faces=[];self.values=[]
        links=F.links(edit) if edit else None
        self.sources=[a for a,_ in links] if links else list(objects)
        selected=w.item()
        if not edit and selected in objects:
            objects=[selected]+[o for o in objects if o!=selected]
        for i,title in enumerate(['Fixed part/القطعة الثابتة','Moving part/القطعة المتحركة']):
            self.selector(lay,title)
            part=W.QComboBox();face=W.QComboBox()
            for c in (part,face):
                c.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.parts.append(part);self.faces.append(face)
            lay.addWidget(part);lay.addWidget(face)
            for obj in ([links[i][0]] if edit else objects):
                part.addItem(obj.Label+'  ·  '+obj.Name,obj.Name)
            part.setCurrentIndex(0 if edit else i)
            part.setEnabled(not edit)
            self.fill(i,links[i][1] if edit else w.face[1] if not axis and not i and w.face else None)
            part.currentIndexChanged.connect(lambda _,i=i:self.switch(i))
            face.currentIndexChanged.connect(self.preview)
        if not edit and w.face and selected in objects and not axis:self.activate(1)
        form=W.QFormLayout();lay.addLayout(form)
        for i,(label,value) in enumerate(zip(['U · mm','V · mm','Gap · mm/فاصل مم','Rotation/دوران'],F.params(edit) if edit else [0]*4)):
            if axis and i<2:continue
            if axis and i==2:label='Axial offset · mm/إزاحة محورية مم'
            field=w.spin(value,0 if not axis and i==2 else -1e6,i==3)
            field.setKeyboardTracking(False)
            self.values.append(field);form.addRow(t(label),field)
            field.valueChanged.connect(self.preview)
        self.flip=W.QCheckBox(t('Reverse axis/عكس المحور'))
        if axis:
            lay.addWidget(self.flip)
            self.flip.setChecked(bool(edit and edit.ReverseAxis))
            self.flip.toggled.connect(self.preview)
    def obj(self,i):return self.w.d.getObject(self.parts[i].currentData())
    def switch(self,i):
        self.fill(i)
        self.preview()
    def fill(self,i,sub=None):
        combo=self.faces[i]
        with C.QSignalBlocker(combo):
            combo.clear()
            best=-2
            for index,f in enumerate(self.obj(i).Shape.Faces,1):
                if self.axis:
                    if not isinstance(f.Surface,Part.Cylinder):continue
                    key='Face'+str(index)
                    frame,_=F.reference(self.obj(i),key,True)
                    pos=frame.Base
                    combo.addItem('%s  Ø%.3f   (%g, %g, %g)'%(key,2*f.Surface.Radius,*[round(x,2) for x in pos]),key)
                    u,_,v,_=f.ParameterRange
                    inside=f.normalAt(u,v).dot(f.valueAt(u,v)-pos)<0
                    score=int(inside==(i==0))
                    if score>best:best=score;combo.setCurrentIndex(combo.count()-1)
                    continue
                if not isinstance(f.Surface,Part.Plane):continue
                normal=f.normalAt(0,0)
                key='Face'+str(index)
                axis=max(range(3),key=lambda n:abs(normal[n]))
                direction=('+' if normal[axis]>0 else '−')+'XYZ'[axis] if abs(normal[axis])>.9999 else '%.2f %.2f %.2f'%tuple(normal)
                combo.addItem('%s   %s   ·   %.2f mm²'%(key,direction,f.Area),key)
                score=normal.z*(-1 if i else 1)
                if score>best:best=score;combo.setCurrentIndex(combo.count()-1)
            if sub:combo.setCurrentIndex(combo.findData(sub))
    def args(self):
        values=([0,0] if self.axis else [])+[s.value() for s in self.values]
        return (*[(self.obj(i),self.faces[i].currentData()) for i in range(2)],values)
    def candidate(self,name,point):
        if self.parts[self.active].findData(name)<0:return
        obj=self.w.d.getObject(name)
        vertex=Part.Vertex(A.Vector(*point))
        _,j=min((f.distToShape(vertex)[0],k) for k,f in enumerate(obj.Shape.Faces,1))
        key='Face'+str(j)
        if isinstance(obj.Shape.getElement(key).Surface,Part.Cylinder if self.axis else Part.Plane):return obj,key

    def pick(self,name,point):
        if not name:return
        i=self.active
        index=self.parts[i].findData(name)
        if index<0:
            self.info.setText(self.w.t('Choose a face on the indicated part/اختار وجه على القطعة المحددة'))
            return
        ref=self.candidate(name,point)
        if not ref:
            self.info.setText(self.w.t('Pick a cylindrical face/اختار وجه أسطواني' if self.axis else 'Pick a flat face/اختار وجه مستوي'))
            return
        _,key=ref
        if not self.editName and self.swapIfNeeded(self.parts,i,name):self.fill(1-i)
        with C.QSignalBlocker(self.parts[i]):self.parts[i].setCurrentIndex(index)
        self.fill(i,key)
        self.activate(1-i)
        self.preview()

    def render(self):
        base,part,values=self.args()
        for i,(o,key) in enumerate((base,part)):self.markShape(o.Shape.getElement(key),i,True)
        mounted=F.pose(base,part,values,concentric=self.axis,flip=self.flip.isChecked())
        self.w.v.showResult(mounted)
        for a in self.w.v.solidPreview:a.GetProperty().SetOpacity(.66)
        self.ghost([part[0].Name])
        for item,_ in self.original:item.GetProperty().SetOpacity(.32)
        center=mounted.BoundBox.Center
        frame,_=F.reference(*base,self.axis)
        directions=[frame.Rotation.multVec(v) for v in (A.Vector(1,0,0),A.Vector(0,1,0),A.Vector(0,0,1))]
        self.handles(center,([None,None] if self.axis else [])+self.values[:-1],directions)
        self.dimension(center,'Offset' if self.axis else 'Gap',self.values[-2],95,70)
        self.dimension(center,'Angle',self.values[-1],105,-72)
        if not self.axis:
            self.dimension(center,'U',self.values[0],-100,72)
            self.dimension(center,'V',self.values[1],-100,-72)
        self.info.setText(self.w.t('Orange • fixed   Teal • moving/برتقالي • ثابت   فيروزي • متحرك'))
        if self.axis:
            radii=[obj.Shape.getElement(key).Surface.Radius for obj,key in (base,part)]
            self.info.setText(self.w.t('Diameter difference/فرق القطر')+'  %.3f mm'%(2*abs(radii[0]-radii[1])))

    def commit(self):
        self.result=F.apply(*self.args(),edit=self.w.d.getObject(self.editName) if self.editName else None,
                            concentric=self.axis,flip=self.flip.isChecked())
        self.accept()

def open_editor(w,edit=None,axis=False):
    if edit:axis=F.axial(edit)
    objects=[] if edit else choices(w,axis)
    if not edit and len(objects)<2:
        if axis:raise ValueError(w.t('Two solids with cylindrical faces required/محتاج جسمين لكل منهم سطح أسطواني'))
        raise ValueError(w.t('Create two separate solids in the same part first/اعمل جسمين منفصلين في نفس الملف الأول'))
    w.v.highlightFace()
    dlg=Editor(w,objects,edit,axis)
    if dlg.exec():
        w.changed(dlg.result);w.ribbon(6);w.v.view('fit')
