"""Pick and place directly in the assembly viewport."""
from PySide6 import QtWidgets as W,QtCore as C
from vtkmodules.vtkCommonMath import vtkMatrix4x4
from feature_panel import PickPanel
import component_motion as M
from studio_activity import busy

MOVE='Move component/تحريك قطعة'
LOCK='Fix or float/تثبيت أو تحرير'

class Editor(PickPanel):
    def __init__(self,w,objects,selected,lock):
        super().__init__(w)
        self.lock=lock
        self.objects=objects
        self.changedActors=[]
        self.previewSketch=None
        self.result=None
        lay=self.setup(LOCK if lock else MOVE)
        self.hint=w.t('Pick a component on the model/اختار قطعة من المجسم' if lock else
                      'Pick a part • drag arrows • Shift rounds to mm/اختار قطعة واسحب الأسهم • Shift للتقريب')
        self.parts=W.QComboBox()
        self.parts.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        for obj in objects:self.parts.addItem(('⚓ ' if M.fixed(obj) else '')+obj.Label)
        lay.addWidget(self.parts)
        self.fields=[]
        self.supports=[]
        self.seat=None
        if lock:
            self.pin=W.QCheckBox(w.t('Fixed in assembly/ثابتة في التجميع'))
            lay.addWidget(self.pin)
        else:
            self.seat=W.QCheckBox(w.t('Place on two faces/وضع على وشّين'))
            self.flush=W.QCheckBox(w.t('Flush at high end/محاذاة الطرف الأعلى'))
            self.linkSeat=W.QCheckBox(w.t('Link to supports/ربط بالدعامتين'))
            self.linkSeat.setToolTip(w.t('Follows both faces. Rotated supports retain their sketch origins when resized./يتبع الوشين ويحافظ على أصل رسم الدعامتين عند تغيير المقاس.'))
            self.linkSeat.setChecked(True)
            self.linkSeat.setVisible(False)
            self.linkSeat.toggled.connect(self.queue)
            self.flush.setChecked(True)
            self.flush.setVisible(False)
            self.seat.toggled.connect(self.seating)
            self.flush.toggled.connect(self.queue)
            lay.addWidget(self.seat)
            lay.addWidget(self.linkSeat)
            lay.addWidget(self.flush)
            for title,keys in [('Translation · mm/إزاحة مم','XYZ'),('Rotate about center · °/دوران حول المركز بالدرجات','XYZ')]:
                lay.addWidget(W.QLabel(w.t(title)))
                form=W.QFormLayout()
                lay.addLayout(form)
                for k in keys:
                    angle=len(self.fields)>=3
                    field=w.spin(0,-360 if angle else -1e6,angle)
                    field.setDecimals(9)
                    field.setKeyboardTracking(False)
                    self.fields.append(field)
                    field.valueChanged.connect(self.queue)
                    form.addRow(k,field)
                    if angle:
                        field.setMaximum(360)
                        bar=W.QSlider(C.Qt.Horizontal)
                        self.seat.toggled.connect(bar.setDisabled)
                        bar.setRange(-360,360)
                        bar.valueChanged.connect(field.setValue)
                        def sync(value,b=bar):
                            with C.QSignalBlocker(b):b.setValue(round(value))
                        field.valueChanged.connect(sync)
                        form.addRow(bar)
            reset=w.button(lay,'Reset position/إعادة الموضع',lambda:self.setValues([0]*6))
            self.seat.toggled.connect(reset.setDisabled)
        self.parts.setCurrentIndex(objects.index(selected) if selected in objects else 0)
        self.parts.currentIndexChanged.connect(self.choose)
        self.choose()

    def setValues(self,values):
        for field,value in zip(self.fields,values):field.setValue(value)
        self.preview()

    def choose(self,*_):
        self.supports=[]
        self.obj=self.objects[self.parts.currentIndex()]
        self.members={x.Name for x in M.branch(self.obj)}
        self.center=(self.obj.MoveSource if M.ours(self.obj) else self.obj).Shape.BoundBox.Center
        if self.lock:
            self.pin.setChecked(not M.fixed(self.obj))
            self.preview()
        else:
            if M.seated(self.obj):
                self.seat.setChecked(True)
                self.linkSeat.setChecked(True)
                self.flush.setChecked(self.obj.FlushEnd)
                self.supports=M.seat_refs(self.obj)
            values=M.values(self.obj)
            self.inverse=M.shift(self.center,values).inverse()
            self.actors=[item for item,name in self.input.items.items() if name in self.members]
            self.setValues(values)

    def seating(self,on):
        self.supports=[]
        self.flush.setVisible(on)
        self.linkSeat.setVisible(on)
        for field in self.fields:field.setEnabled(not on)
        if not on:self.setValues(M.values(self.obj))
        else:self.preview()

    def pick(self,name,point):
        if not name:return
        if self.seat and self.seat.isChecked():
            import face_ops
            if name in self.members:
                self.info.setText(self.w.t('Pick a different component/اختار قطعة تانية'))
                return
            obj=self.w.d.getObject(name)
            try:key=face_ops.nearest(obj,point)
            except ValueError as exc:
                self.info.setText(str(exc))
                return
            if len(self.supports)==2:self.supports=[]
            self.supports.append((obj,key))
            self.preview()
            return
        selected=M.root(self.w.d.getObject(name))
        for i,obj in enumerate(self.objects):
            if obj==selected:
                self.parts.setCurrentIndex(i)
                return
        self.info.setText(self.w.t('Choose a free solid/اختار قطعة حرة'))

    def clearPreview(self):
        for item,matrix in self.changedActors:item.SetUserMatrix(matrix)
        self.changedActors.clear()
        if self.previewSketch is not None:
            self.input.notes.set(self.previewSketch)
            self.previewSketch=None
        super().clearPreview()

    def render(self):
        obj=self.obj
        if self.lock:
            self.markShape(obj.Shape,0)
            self.info.setText(self.w.t('Currently fixed/ثابتة حاليًا' if M.fixed(obj) else 'Currently free/حرة حاليًا'))
            return
        M.validate(obj)
        seated=self.seat.isChecked()
        if seated:
            faces=[piece.Shape.getElement(key) for piece,key in self.supports]
            for i,face in enumerate(faces):self.markShape(face,i,True)
            if len(self.supports)<2:
                raise ValueError(self.w.t('Pick two coplanar supports/اختار وشّين على مستوى واحد')+f' · {len(self.supports)}/2')
            params=M.seat_panel(obj,faces,self.flush.isChecked())
            for field,value in zip(self.fields,params):
                with C.QSignalBlocker(field):field.setValue(value)
        params=[v.value() for v in self.fields]
        pose=M.shift(self.center,params)
        change=pose.multiply(self.inverse)
        notes=self.input.notes
        if notes.sketch is not None:
            owner=notes.owner
            if owner.Name in self.members or getattr(getattr(owner,'Tip',None),'Name',None) in self.members:
                self.previewSketch=notes.sketch
                notes.set(self.previewSketch,change)
        matrix=vtkMatrix4x4()
        matrix.DeepCopy(change.toMatrix().A)
        # Transform already tessellated actors, including the score overlay.
        for item in self.actors:
            self.changedActors.append((item,item.GetUserMatrix()))
            item.SetUserMatrix(matrix)
        if seated:
            self.info.setText(self.w.t('Linked · follows both supports/مرتبط · يتبع الدعامتين') if self.linkSeat.isChecked() else self.w.t('Placement only · no mate. Pick again to restart/وضع فقط بدون علاقة · اضغط لإعادة الاختيار'))
            return
        p=pose.multVec(self.center)
        self.handles(p,self.fields[:3])
        self.dimension(p,'X',self.fields[0],105,70)
        self.dimension(p,'Y',self.fields[1],-105,70)
        self.dimension(p,'Z',self.fields[2],100,-70)
        self.info.setText(str(len(self.members))+' · '+self.w.t('Free placement • collisions unchecked/تحريك حر • بدون فحص التداخل'))

    @busy('Moving assembly/تحريك التجميع')
    def commit(self):
        if self.lock:
            M.pin(self.obj,self.pin.isChecked())
            self.result=self.obj
        elif self.seat.isChecked() and self.linkSeat.isChecked():
            self.result=M.attach(self.obj,self.supports,self.flush.isChecked())
        else:self.result=M.apply(self.obj,[v.value() for v in self.fields],detach=True)
        self.accept()

def open_editor(w,lock=False):
    if w.editing() or w.pencil.active:raise ValueError(w.t('Finish sketch first/أنهِ الاسكتش أولًا'))
    objects=[o for o in w.visible_objects(w.d) if not M.parent(o) and len(o.Shape.Solids)==1]
    if not objects:raise ValueError(w.t('Select a free component/اختار قطعة حرة'))
    selected=w.item()
    if selected is not None and selected==w.v.notes.sketch:
        owner=w.v.notes.owner
        selected=getattr(owner,'Tip',None) or owner
        if M.root(selected) not in objects:
            raise ValueError(w.t('Select the visible solid to move/اختار المجسم الظاهر للتحريك'))
    if selected:selected=M.root(selected)
    if M.ours(selected) and selected not in objects:
        raise ValueError(w.t('Edit the downstream mate or joint/عدّل علاقة التركيب أو التعشيق التابعة للقطعة'))
    w.v.highlightFace()
    dlg=Editor(w,objects,selected,lock)
    if dlg.exec():
        w.changed(dlg.result)
        w.ribbon(6)
        w.v.view('fit')

LINK='Rigid link/ربط ثابت'

class LinkPanel(PickPanel):
    def __init__(self,w):
        super().__init__(w)
        lay=self.setup(LINK)
        self.hint=w.t('Pick the leader, then the part that follows it/اختار القطعة القائدة ثم القطعة التابعة')
        self.refs=[None,None]
        self.labels=[]
        for title in ('Leader/القائد','Follower/التابع'):
            self.selector(lay,title)
            label=W.QLabel('—')
            label.setWordWrap(True)
            self.labels.append(label)
            lay.addWidget(label)

    def pick(self,name,point):
        if not name:return
        o=self.w.d.getObject(name)
        self.refs[self.active]=o
        self.labels[self.active].setText(o.Label)
        self.activate(1-self.active)
        self.preview()

    def render(self):
        if not all(self.refs):raise ValueError(self.hint)
        M.can_link(*self.refs)
        for i,obj in enumerate(self.refs):self.markShape(obj.Shape,i)
        self.info.setText(self.w.t('Keeps current spacing and orientation/يحافظ على المسافة والاتجاه الحاليين'))

    @busy('Linking parts/ربط القطع')
    def commit(self):
        self.result=M.link(*self.refs)
        self.accept()

def rigid(w):
    if w.editing() or w.pencil.active:raise ValueError(w.t('Finish sketch first/أنهِ الاسكتش أولًا'))
    w.v.highlightFace()
    dlg=LinkPanel(w)
    if dlg.exec():
        w.changed(dlg.result)
        w.ribbon(6)
