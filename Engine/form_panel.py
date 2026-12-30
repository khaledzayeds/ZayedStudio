"""Desktop section selection. Preview and commit share zayed_forms.build."""
import FreeCAD as A,Part
from PySide6 import QtWidgets as W,QtCore as C
from feature_panel import PickPanel
import zayed_forms as F

class FormPanel(PickPanel):
    def __init__(self,w,mode,obj):
        super().__init__(w)
        self.mode,self.obj=mode,obj
        self.curve=mode in F.CURVES
        from forms_ui import names
        lay=self.setup(mode+'/'+names[mode])
        self.resultObject=None
        self.skipped=set()
        if self.curve:
            self.setupCurve(lay)
            return
        self.hint=w.t('Select sections in sequence • click a row to replace it/اختار المقاطع بالترتيب • اضغط على صف لتغييره')
        blocked={x.Name for x in [obj,*obj.InListRecursive]} if obj else set()
        if mode=='Thicken':
            self.hint=w.t('Pick a surface • click the thickness to edit/اختار سطح واضغط على السمك لتعديله')
            self.sources=[s for s in w.d.Objects if s.Name not in blocked and F.surface(s)]
            if not self.sources:raise ValueError(w.t('Create a surface first/اعمل سطح الأول'))
            self.options=list(self.sources)
            self.rows=[]
            self.rowLayout=W.QVBoxLayout()
            lay.addLayout(self.rowLayout)
            self.minCount=1
            value=obj.SignedThickness if obj else 1
            self.depth=w.spin(abs(value),.001)
            self.depth.setKeyboardTracking(False)
            lay.addWidget(W.QLabel(w.t('Thickness • mm/السمك مم')))
            lay.addWidget(self.depth)
            self.reverse=W.QCheckBox(w.t('Reverse direction/عكس الاتجاه'))
            self.reverse.setChecked(value<0)
            lay.addWidget(self.reverse)
            self.depth.valueChanged.connect(self.queue)
            self.reverse.toggled.connect(self.preview)
            self.append(obj.Sources[0] if obj else w.item() if w.item() in self.sources else None)
            return
        shapes=[o for o in w.visible_objects(w.d) if o.Shape.Faces]
        profiles=[o for o in w.d.Objects if F.source(o) and not o.Shape.isNull()]
        refs=F.sections(obj) if obj else []
        self.sources=list(dict.fromkeys(s for s in profiles+shapes+list(obj.Sources if obj else []) if s.Name not in blocked))
        if not self.sources:raise ValueError(w.t('Create a sketch, curve or body first/ارسم مقطع أو منحنى أو جسم الأول'))
        self.kind=W.QComboBox()
        if mode=='Round sweep':
            self.diameter=w.spin(obj.SignedThickness if obj else 4,.001)
            self.diameter.setKeyboardTracking(False)
            lay.addWidget(W.QLabel(w.t('Diameter • mm/القطر مم')))
            lay.addWidget(self.diameter)
            self.diameter.valueChanged.connect(self.queue)
        self.kind.addItems([w.t(x) for x in ('Edge or sketch/حافة أو اسكتش','Face perimeter/محيط الوجه')])
        if mode=='Planar face':self.kind.setCurrentIndex(1)
        if mode!='Round sweep':lay.addWidget(self.kind)
        note=W.QLabel(w.t('Click profiles in order. For a face only the outer perimeter is used./اختار المقاطع بالترتيب. للوجه بنستخدم المحيط الخارجي فقط.'))
        note.setWordWrap(True)
        if mode!='Round sweep':lay.addWidget(note)
        else:self.hint=w.t('Pick an open path/اختار مسار مفتوح')
        self.rows=[]
        self.options=[s for s in self.sources if F.source(s)]
        for ref in refs:self.addOption(ref)
        self.minCount=2 if mode in F.LOFTS+F.SWEEPS else 1
        if not refs and self.minCount==1 and w.item() in self.options:refs=[w.item()]
        self.rowLayout=W.QVBoxLayout()
        lay.addLayout(self.rowLayout)
        for i in range(max(self.minCount,len(refs))):self.append(refs[i] if i<len(refs) else None)
        self.activate(0)
        if mode in ('Loft','Surface loft'):
            row=W.QHBoxLayout()
            lay.addLayout(row)
            w.button(row,'+ Section/+ مقطع',lambda:self.append(None))
            w.button(row,'Remove last/حذف الأخير',self.pop)
            self.straight=W.QCheckBox(w.t('Straight sections/وصل مستقيم'))
            self.straight.setChecked(bool(obj and obj.Straight))
            self.straight.toggled.connect(self.preview)
            lay.addWidget(self.straight)
        if mode=='Revolve':
            self.axis=W.QComboBox()
            self.axis.addItems(['X','Y','Z'])
            self.axis.setCurrentText(obj.Axis if obj else 'Y')
            self.angle=w.spin(obj.Degrees if obj else 360,.01,True)
            self.angle.setMaximum(360)
            lay.addWidget(W.QLabel(w.t('Axis and angle/المحور والزاوية')))
            lay.addWidget(self.axis)
            lay.addWidget(self.angle)
            self.axis.currentIndexChanged.connect(self.preview)
            self.angle.valueChanged.connect(self.queue)

    def addOption(self,ref):
        if ref not in self.options:
            self.options.append(ref)
            for row in self.rows:row.addItem(self.label(ref))

    def label(self,ref):
        return ref[0].Label+' · '+ref[1] if isinstance(ref,tuple) else ref.Label

    def append(self,ref):
        i=len(self.rows)
        label=('Profile/المقطع','Path/المسار')[i] if self.mode in F.SWEEPS else f'Section {i+1}/مقطع {i+1}'
        if self.mode=='Thicken':label='Surface/السطح'
        if self.mode=='Round sweep':label='Path/المسار'
        self.selector(self.rowLayout,label)
        row=W.QComboBox()
        row.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        row.addItem(self.w.t('Pick on model/اختار على المجسم'))
        for option in self.options:row.addItem(self.label(option))
        if ref:row.setCurrentIndex(self.options.index(ref)+1)
        self.rows.append(row)
        self.rowLayout.addWidget(row)
        row.currentIndexChanged.connect(lambda _:self.choose(i))
        self.activate(i)
        self.preview()

    def pop(self):
        if len(self.rows)<=self.minCount:return
        for widget in (self.rows.pop(),self.selectors.pop()):
            self.rowLayout.removeWidget(widget)
            widget.deleteLater()
        self.activate(len(self.rows)-1)
        self.preview()

    def choose(self,index):
        self.activate((index+1)%len(self.rows))
        self.preview()

    def candidate(self,name,point):
        if self.curve or not name:return
        src=self.w.d.getObject(name)
        if src not in self.sources:return
        if self.mode=='Thicken':return src,''
        key=''
        if not F.source(src):
            face=self.kind.currentIndex()==1
            shapes=src.Shape.Faces if face else src.Shape.Edges
            vertex=Part.Vertex(A.Vector(*point))
            dist,i=min((s.distToShape(vertex)[0],i) for i,s in enumerate(shapes,1))
            if not face and dist>self.input.cam.GetParallelScale()*24/max(1,self.input.height()):
                return
            key=('Face' if face else 'Edge')+str(i)
        return src,key

    def pick(self,name,point):
        if self.curve or not name:return
        pair=self.candidate(name,point)
        if not pair:
            if self.mode=='Thicken':
                self.info.setText(self.hint)
                return
            self.info.setText(self.w.t('Click nearer an edge or choose Face perimeter/اقترب من الحافة أو اختار محيط الوجه'))
            return
        ref=pair if pair[1] else pair[0]
        self.addOption(ref)
        row=self.rows[self.active]
        with C.QSignalBlocker(row):row.setCurrentIndex(1+self.options.index(ref))
        self.choose(self.active)

    def setupCurve(self,lay):
        w=self.w
        self.hint=w.t('Click to add points • select a number and drag XYZ arrows • Shift rounds to mm/اضغط لإضافة نقط • اختار رقم واسحب الأسهم • Shift للتقريب')
        self.points=list(self.obj.Points) if self.obj else []
        self.index=0
        self.plane=W.QComboBox()
        self.plane.addItems(['XY','XZ','YZ'])
        self.offset=w.spin(0)
        lay.addWidget(W.QLabel(w.t('Drawing plane and offset/مستوى الرسم والبعد')))
        lay.addWidget(self.plane)
        lay.addWidget(self.offset)
        self.fields=[]
        form=W.QFormLayout()
        lay.addLayout(form)
        self.number=W.QComboBox()
        form.addRow(w.t('Point/نقطة'),self.number)
        for axis in 'XYZ':
            field=w.spin(0)
            field.setKeyboardTracking(False)
            form.addRow(axis,field)
            field.valueChanged.connect(self.updatePoint)
            self.fields.append(field)
        self.number.currentIndexChanged.connect(self.toggle)
        w.button(lay,'Add XYZ/إضافة نقطة',lambda:self.addPoint(A.Vector(*[f.value() for f in self.fields])))
        w.button(lay,'Remove point/حذف النقطة',self.removePoint)
        self.closed=W.QCheckBox(w.t('Closed/مغلق'))
        self.closed.setChecked(bool(self.obj and self.obj.Closed))
        self.closed.toggled.connect(self.preview)
        lay.addWidget(self.closed)
        self.selectPoint(0)
        self.sources=[o for o in w.visible_objects(w.d) if o!=self.obj]
        self.fitCurve=bool(self.obj)

    def selectPoint(self,index):
        with C.QSignalBlocker(self.number):
            self.number.clear()
            self.number.addItems([str(i+1) for i in range(len(self.points))])
            self.number.addItem(self.w.t('New XYZ/نقطة جديدة'))
        self.toggle(index)

    def toggle(self,index):
        self.index=index
        with C.QSignalBlocker(self.number):self.number.setCurrentIndex(index)
        if 0<=index<len(self.points):
            for f,value in zip(self.fields,self.points[index]):
                with C.QSignalBlocker(f):f.setValue(value)
        self.preview()

    def addPoint(self,p):
        self.points.append(p)
        self.selectPoint(len(self.points)-1)

    def updatePoint(self):
        if self.index<len(self.points):
            self.points[self.index]=A.Vector(*[f.value() for f in self.fields])
            self.queue()

    def removePoint(self):
        if self.index<len(self.points):
            self.points.pop(self.index)
            self.selectPoint(max(0,self.index-1))

    def eventFilter(self,obj,event):
        if self.curve and obj is self.input and event.type()==C.QEvent.MouseButtonRelease and event.button()==C.Qt.LeftButton:
            start=obj.start
            if start is not None and (event.position()-start).manhattanLength()<4:
                obj.start=None
                axis=2-self.plane.currentIndex()
                direction=A.Vector(*obj.cam.GetDirectionOfProjection())
                if abs(direction[axis])<1e-6:
                    self.info.setText(self.w.t('Orbit to see the plane/لف المجسم لإظهار المستوى'))
                    return True
                p=A.Vector(*obj.world(event.position()))
                p=p+direction*((self.offset.value()-p[axis])/direction[axis])
                if event.modifiers() & C.Qt.ShiftModifier:
                    p=A.Vector(*(self.offset.value() if i==axis else round(x) for i,x in enumerate(p)))
                self.addPoint(p)
                return True
        return super().eventFilter(obj,event)

    def args(self):
        if self.curve:return dict(points=self.points,closed=self.closed.isChecked())
        refs=[self.options[row.currentIndex()-1] if row.currentIndex()>0 else None for row in self.rows]
        if self.mode=='Thicken':
            if not refs[0]:raise ValueError(self.hint)
            self.markShape(refs[0].Shape,0)
            return dict(refs=refs,thickness=self.depth.value()*(-1 if self.reverse.isChecked() else 1))
        for i,ref in enumerate(refs):
            if ref:self.markShape(F.wire(ref),i)
        if None in refs:raise ValueError(self.w.t('Select the highlighted section/اختار المقطع المحدد'))
        args=dict(refs=refs)
        if self.mode=='Round sweep':args['thickness']=self.diameter.value()
        if self.mode in ('Loft','Surface loft'):args['ruled']=self.straight.isChecked()
        if self.mode=='Revolve':args.update(axis=self.axis.currentText(),angle=self.angle.value())
        return args

    def render(self):
        if self.curve:
            if self.index<len(self.points):self.handles(self.points[self.index],self.fields)
            for i,p in enumerate(self.points):self.callouts.append((p,str(i+1),i,0,22))
            if len(self.points)>1 and all((a-b).Length>1e-6 for a,b in zip(self.points,self.points[1:])):
                self.markShape(Part.makePolygon(self.points),2)
        args=self.args()
        shape=F.build(self.mode,**args)
        self.validArgs=args
        if self.curve:
            self.markShape(shape,1)
            if self.fitCurve:
                self.frameView('fit')
                self.fitCurve=False
            self.info.setText(f'{shape.Length:.3f} mm')
        else:
            self.drawShape(shape,(.22,.8,.84),.65)
            if self.mode=='Round sweep':
                self.dimension(shape.BoundBox.Center,'Ø',self.diameter)
                self.info.setText(f'{shape.Volume:.2f} mm³')
                return
            if self.mode=='Thicken':
                self.dimension(shape.BoundBox.Center,self.w.t('Thickness/السمك'),self.depth)
                self.info.setText(f'{shape.Volume:.2f} mm³')
                return
            if self.mode=='Revolve':self.dimension(shape.BoundBox.Center,'Angle',self.angle)
            self.info.setText(f'{shape.Area:.2f} mm²')
    def commit(self):
        self.resultObject=F.change(self.w.d,self.mode,obj=self.obj,**self.validArgs)
        self.accept()


class MoveSection(PickPanel):
    """Transform disposable wires while dragging. Move only the sketch on Apply."""
    def __init__(self,w):
        super().__init__(w)
        lay=self.setup('Move section/نقل مقطع')
        self.hint=w.t('Select a free sketch • drag XYZ • Shift rounds to mm/اختار اسكتش حر • اسحب الأسهم • Shift للتقريب')
        self.sources=[s for s in w.d.Objects if s.TypeId==F.SK and s.MapMode=='Deactivated' and s.Shape.Edges]
        if not self.sources:raise ValueError(w.t('Create a free sketch first/ارسم اسكتش حر الأول'))
        self.combo=W.QComboBox()
        for s in self.sources:self.combo.addItem(s.Label,s.Name)
        lay.addWidget(self.combo)
        self.fields=[]
        for axis in 'XYZ':
            field=w.spin(0)
            field.setPrefix(axis+'  ')
            field.setSuffix(' mm')
            lay.addWidget(field)
            self.fields.append(field)
            field.valueChanged.connect(self.queue)
        if w.item() in self.sources:self.combo.setCurrentIndex(self.sources.index(w.item()))
        self.combo.currentIndexChanged.connect(self.change)
        self.change()

    def pick(self,name,point):
        index=self.combo.findData(name)
        if index>=0:self.combo.setCurrentIndex(index)

    def change(self):
        self.section=self.sources[self.combo.currentIndex()]
        for f,value in zip(self.fields,self.section.Placement.Base):
            with C.QSignalBlocker(f):f.setValue(value)
        self.preview()

    def render(self):
        self.origin=A.Vector(*[f.value() for f in self.fields])
        s=self.section
        shape=s.Shape.copy()
        shape.translate(self.origin-s.Placement.Base)
        self.markShape(shape,0)
        center=shape.BoundBox.Center
        self.handles(center,self.fields)
        for i,f in enumerate(self.fields):self.dimension(center,'XYZ'[i],f,105,88-38*i)
        forms=[o for o in s.InList if F.ours(o)]
        if forms:
            moved=F.wire(s).copy()
            moved.translate(self.origin-s.Placement.Base)
            for o in forms:
                trial=F.build(o.Operation,F.sections(o),axis=o.Axis,angle=o.Degrees,ruled=o.Straight,overrides={s:moved},thickness=getattr(o,'SignedThickness',1))
                self.drawShape(trial,(.28,.83,.8),.56)
        self.info.setText(self.w.t('Linked forms/الأشكال المرتبطة')+'  '+str(len(forms)))

    def commit(self):
        F.move(self.section,self.origin)
        self.accept()
