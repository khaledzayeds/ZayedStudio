from PySide6 import QtWidgets as W,QtCore as C
import mate_rules as R
import Part,FreeCAD as A
from feature_panel import PickPanel
import face_mate as F, model as M

def choices(w,axis=False):
    return [o for o in w.visible_objects(w.d) if o.TypeId!=M.SK and not hasattr(o,'VectorData')
            and len(o.Shape.Solids)==1 and any(isinstance(f.Surface,Part.Cylinder if axis else Part.Plane) for f in o.Shape.Faces)]

class Editor(PickPanel):
    def __init__(self,w,objects,edit,axis=False,kind="Planar"):
        super().__init__(w)
        self.w=w
        self.editName=edit.Name if edit else None
        t=w.t
        self.axis=axis
        self.kind=kind
        self.other=list(R.options(edit)[2])
        lay=self.setup('Concentric mate/توحيد المحاور' if axis else R.LABELS[kind])
        self.hint=t('Pick the fixed face, then the moving face  ·  Edit values on the model/اختار الوجه الثابت ثم المتحرك  •  عدّل المقاس على المجسم')
        if kind in R.LINES:self.hint=t('Pick the fixed then moving reference on the model/اختر المرجع الثابت ثم المتحرك على المجسم')
        if kind=='Tangent':self.hint=t('Pick plane then external cylinder/اختر مستوى ثم سطح أسطوانة خارجي')
        if kind in R.CENTER:self.hint=t('Pick two parallel faces per part/اختر وجهين متوازيين لكل قطعة')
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
            self.fill(i,links[i][1] if edit else w.face[1] if not axis and kind not in R.LINES and not i and w.face else None)
            part.currentIndexChanged.connect(lambda _,i=i:self.switch(i))
            face.currentIndexChanged.connect(self.preview)
        if not edit and w.face and selected in objects and not axis and kind not in R.LINES:self.activate(1)
        self.pairs=[list(p) for p in F.guides(edit)]
        if kind in R.CENTER:
            for j,name in enumerate(('Other fixed face/الوجه الثابت الآخر','Other moving face/الوجه المتحرك الآخر')):
                self.selector(lay,name)
                self.updateOther(j)
        if not axis and kind=='Planar':
            self.capture=w.button(lay,'Keep position/حفظ الوضع الحالي',self.keep)
            self.capture.setToolTip(t('Detect flush side references from opposing faces/تحديد المراجع الجانبية المتطابقة من وجهين متقابلين'))
            for j,axisName in enumerate('UV'):
                row=W.QHBoxLayout()
                lay.addLayout(row)
                for role in ('Fixed/ثابت','Moving/متحرك'):
                    button=self.selector(row,role)
                    button.setToolTip(axisName+' · '+t(role))
                clear=W.QPushButton('×')
                clear.setToolTip(t('Clear side references/إلغاء المراجع الجانبية'))
                clear.clicked.connect(lambda _,j=j:self.clearPair(j))
                row.addWidget(clear)
                self.updatePair(j)
        form=W.QFormLayout()
        form.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
        lay.addLayout(form)
        for i,(label,value) in enumerate(zip(['U · mm','V · mm','Gap · mm/فاصل مم','Rotation/دوران'],F.params(edit) if edit else [0]*4)):
            if axis and i<2:continue
            if axis and i==2:label='Axial offset · mm/إزاحة محورية مم'
            field=w.spin(value,0 if not axis and i==2 else -1e6,i==3)
            field.setKeyboardTracking(False)
            self.values.append(field);form.addRow(t(label),field)
            field.valueChanged.connect(self.preview)
            if (i==2 and kind in R.CENTER+R.LINES+('Coincident','Tangent')) or (kind in R.LINES and (i<2 or kind=='Point')):
                field.setEnabled(False)
        self.tilt=None
        if kind=='Angle':
            self.tilt=w.spin(edit.Inclination if edit else 45,.01,True)
            self.tilt.setMaximum(179.99)
            form.addRow(t('Inclination/الميل'),self.tilt)
            self.tilt.valueChanged.connect(self.preview)
        self.flip=W.QCheckBox(t('Reverse axis/عكس المحور'))
        if kind!='Point':
            if not axis:self.flip.setText(t('Flip alignment/عكس المحاذاة'))
            lay.addWidget(self.flip)
            self.flip.setChecked(bool(getattr(edit,'ReverseAxis',False)))
            self.flip.toggled.connect(self.preview)
    def extra(self):
        return dict(kind=self.kind,tilt=self.tilt.value() if self.tilt else 0,other=self.other)
    def updateOther(self,i):
        self.selectors[2+i].setText(self.w.t(('Other fixed/الثابت الآخر','Other moving/المتحرك الآخر')[i])+' · '+(self.other[i] or '…'))
    def resetGuides(self):
        if self.kind in R.CENTER:
            self.other=['','']
            for j in range(2):self.updateOther(j)
        elif not self.axis and self.kind=='Planar':
            for j in range(2):
                self.pairs[j]=['','']
                self.updatePair(j)
    def keep(self):
        try:values,pairs=F.capture(*self.args()[:2])
        except (ValueError,RuntimeError) as exc:
            self.apply.setEnabled(False)
            self.info.setText(str(exc))
            return
        self.pairs=[list(p) for p in pairs]
        for j in range(2):self.updatePair(j)
        for field,value in zip(self.values,values):
            with C.QSignalBlocker(field):field.setValue(value)
        self.preview()
    def obj(self,i):return self.w.d.getObject(self.parts[i].currentData())
    def updatePair(self,j):
        for i,role in enumerate(('Fixed/ثابت','Moving/متحرك')):
            key=self.pairs[j][i] or self.w.t(role)
            self.selectors[2+2*j+i].setText('UV'[j]+' · '+key)

    def clearPair(self,j):
        self.pairs[j]=['','']
        self.updatePair(j)
        self.activate(0)
        self.preview()

    def switch(self,i):
        self.resetGuides()
        self.fill(i)
        self.preview()
    def fill(self,i,sub=None):
        combo=self.faces[i]
        with C.QSignalBlocker(combo):
            combo.clear()
            if self.kind in R.LINES:
                point=self.kind=='Point'
                for j,e in enumerate(self.obj(i).Shape.Vertexes if point else self.obj(i).Shape.Edges,1):
                    if not point and not isinstance(e.Curve,Part.Line):continue
                    k=('Vertex' if point else 'Edge')+str(j)
                    combo.addItem(k,k)
                combo.setCurrentIndex(combo.findData(sub) if sub else -1)
                return
            best=-2
            for index,f in enumerate(self.obj(i).Shape.Faces,1):
                if self.axis or (self.kind=='Tangent' and i):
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
        if self.active>=2 and self.obj(self.active%2).Name!=name:return
        if self.parts[self.active%2].findData(name)<0:return
        obj=self.w.d.getObject(name)
        vertex=Part.Vertex(A.Vector(*point))
        if self.kind in R.LINES:
            pt=self.kind=='Point'
            candidates=[(e.distToShape(vertex)[0],j) for j,e in enumerate(obj.Shape.Vertexes if pt else obj.Shape.Edges,1)
                        if pt or isinstance(e.Curve,Part.Line)]
            if not candidates:return
            return obj,('Vertex' if pt else 'Edge')+str(min(candidates)[1])
        _,j=min((f.distToShape(vertex)[0],k) for k,f in enumerate(obj.Shape.Faces,1))
        key='Face'+str(j)
        if isinstance(obj.Shape.getElement(key).Surface,Part.Cylinder if self.axis or (self.kind=="Tangent" and self.active==1) else Part.Plane):return obj,key

    def pick(self,name,point):
        if not name:return
        i=self.active
        if i>=2:
            ref=self.candidate(name,point)
            if not ref:
                self.info.setText(self.w.t('Pick a flat side on the indicated part/اختار جانب مستوي على القطعة المحددة'))
                return
            if self.kind in R.CENTER:
                self.other[i-2]=ref[1]
                self.updateOther(i-2)
                self.activate(3 if i==2 else 0)
                self.preview()
                return
            j,role=divmod(i-2,2)
            self.pairs[j][role]=ref[1]
            self.updatePair(j)
            self.activate(i+1 if not role else 0)
            self.preview()
            return
        index=self.parts[i].findData(name)
        if index<0:
            self.info.setText(self.w.t('Choose a face on the indicated part/اختار وجه على القطعة المحددة'))
            return
        ref=self.candidate(name,point)
        if not ref:
            self.info.setText(self.hint)
            return
        _,key=ref
        if self.obj(i).Name!=name:self.resetGuides()
        if not self.editName and self.swapIfNeeded(self.parts,i,name):self.fill(1-i)
        with C.QSignalBlocker(self.parts[i]):self.parts[i].setCurrentIndex(index)
        self.fill(i,key)
        self.activate(2 if i==1 and self.kind in R.CENTER else 1-i)
        self.preview()

    def render(self):
        base,part,values=self.args()
        for i,(o,key) in enumerate((base,part)):
            if not key:raise ValueError(self.hint)
            ref=o.Shape.getElement(key)
            if self.kind=='Point':ref=Part.makeSphere(max(.2,o.Shape.BoundBox.DiagonalLength*.009),ref.Point)
            self.markShape(ref,i,self.kind!='Edge')
            if self.other[i]:self.markShape(o.Shape.getElement(self.other[i]),i)
        for pair in self.pairs:
            for i,key in enumerate(pair):
                if key:self.markShape(self.obj(i).Shape.getElement(key),i)
        mounted=F.pose(base,part,values,concentric=self.axis,flip=self.flip.isChecked(),pairs=self.pairs,**self.extra())
        self.w.v.showResult(mounted)
        for a in self.w.v.solidPreview:a.GetProperty().SetOpacity(.66)
        self.ghost([part[0].Name])
        for item,_ in self.original:item.GetProperty().SetOpacity(.32)
        center=mounted.BoundBox.Center
        frame,_=F.reference(*base,self.axis,self.kind)
        directions=[frame.Rotation.multVec(v) for v in (A.Vector(1,0,0),A.Vector(0,1,0),A.Vector(0,0,1))]
        self.handles(center,([None,None] if self.axis else [])+self.values[:-1],directions)
        if self.tilt:self.dimension(center,self.w.t('Inclination/الميل'),self.tilt,0,112)
        if self.values[-2].isEnabled():self.dimension(center,'Offset' if self.axis else 'Gap',self.values[-2],95,70)
        if self.values[-1].isEnabled():self.dimension(center,'Twist',self.values[-1],105,-72)
        if not self.axis and self.kind not in R.LINES:
            self.dimension(center,'U',self.values[0],-100,72)
            self.dimension(center,'V',self.values[1],-100,-72)
        self.info.setText(self.w.t('Orange • fixed   Teal • moving/برتقالي • ثابت   فيروزي • متحرك'))
        if self.axis:
            radii=[obj.Shape.getElement(key).Surface.Radius for obj,key in (base,part)]
            self.info.setText(self.w.t('Diameter difference/فرق القطر')+'  %.3f mm'%(2*abs(radii[0]-radii[1])))

    def commit(self):
        self.result=F.apply(*self.args(),edit=self.w.d.getObject(self.editName) if self.editName else None,
                            concentric=self.axis,flip=self.flip.isChecked(),pairs=self.pairs,**self.extra())
        self.accept()

def open_editor(w,edit=None,axis=False,kind='Planar'):
    if edit and hasattr(edit,'SideLimit'):
        import slot_mate_ui
        return slot_mate_ui.show(w,edit)
    if edit:axis=F.axial(edit);kind=R.options(edit)[0]
    objects=[] if edit else choices(w,axis)
    if not edit and kind in R.LINES+('Tangent',):
        objects=[o for o in w.visible_objects(w.d) if o.TypeId!=M.SK and len(o.Shape.Solids)==1]
    if not edit and len(objects)<2:
        if axis:raise ValueError(w.t('Two solids with cylindrical faces required/محتاج جسمين لكل منهم سطح أسطواني'))
        raise ValueError(w.t('Create two separate solids in the same part first/اعمل جسمين منفصلين في نفس الملف الأول'))
    w.v.highlightFace()
    dlg=Editor(w,objects,edit,axis,kind)
    if dlg.exec():
        w.changed(dlg.result);w.ribbon(6);w.v.view('fit')
