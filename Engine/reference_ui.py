"""Interactive datum planes and projected sketch references."""
from PySide6 import QtCore as C,QtWidgets as W
import FreeCAD as A, Part
import reference_planes as R
from feature_panel import PickPanel

V=A.Vector
MODES=['Offset/إزاحة','Angle/زاوية','Midplane/منتصف وجهين','Three points/ثلاث نقاط']
KINDS={'Face':'Face/وجه','Edge':'Edge/حافة','Vertex':'Vertex/نقطة'}
TITLE='Reference plane/مستوى مرجعي'
CONVERT='Convert entities/تحويل العناصر'

class ReferencePanel(PickPanel):
    def __init__(self,w,edit=None,sketch=None):
        super().__init__(w)
        self.edit,self.sketch=edit,sketch
        self.refs=R.links(edit) if edit else []
        self.result=None
        lay=self.setup(CONVERT if sketch else TITLE)
        target=edit or sketch
        blocked={target,*target.InListRecursive} if target else set()
        self.sources=[o for o in w.visible_objects(w.d) if o not in blocked and o.Shape.Faces]
        for obj,key in self.refs:
            if obj not in self.sources:self.sources.append(obj)
        if not self.sources:raise ValueError(w.t('Create an independent solid first/اعمل جسم مستقل الأول'))
        if w.face and not target:
            obj=w.d.getObject(w.face[0])
            if obj in self.sources:self.refs.append((obj,w.face[1]))
        self.mode=W.QComboBox()
        self.mode.addItems([w.t(x) for x in (list(KINDS.values())[:2] if sketch else MODES)])
        if edit:self.mode.setCurrentIndex(list(R.MODES).index(edit.PlaneMode))
        lay.addWidget(self.mode)
        self.hint=w.t('Select faces or edges • click again to remove/اختار وجوه أو حواف واضغط تاني للإزالة' if sketch else 'Pick the highlighted reference on the model/اختار المرجع المحدد من المجسم')
        self.note=W.QLabel()
        self.note.setWordWrap(True)
        lay.addWidget(self.note)
        if sketch:
            self.listing=W.QListWidget()
            lay.addWidget(self.listing)
            self.listing.itemDoubleClicked.connect(lambda *_:self.remove(self.listing.currentRow()))
            w.button(lay,'Remove selected/إزالة المحدد',lambda:self.remove(self.listing.currentRow()))
        else:
            for i in range(3):self.selector(lay,'Reference/مرجع')
            self.offset=w.spin(edit.Parameter if edit and edit.PlaneMode=='Offset' else 0)
            self.angle=w.spin(edit.Parameter if edit and edit.PlaneMode=='Angle' else 45,-180,True)
            self.angle.setMaximum(180)
            self.offset.setSuffix(' mm')
            for field in [self.offset,self.angle]:
                field.setKeyboardTracking(False)
                field.valueChanged.connect(self.queue)
                lay.addWidget(field)
            self.start=W.QCheckBox(w.t('Start sketch in new body/ابدأ اسكتش في جسم جديد'))
            self.start.setChecked(not edit)
            self.start.setVisible(not edit)
            lay.addWidget(self.start)
        self.mode.currentIndexChanged.connect(self.reset)
        self.reset(initial=True)

    def kind(self):
        if self.sketch:return ('Face','Edge')[self.mode.currentIndex()]
        return self.required[self.active]

    def reset(self,*_,initial=False):
        if not self.sketch:
            self.method=list(R.MODES)[self.mode.currentIndex()]
            self.required=R.MODES[self.method]
            if not initial:self.refs=self.refs[:1] if self.refs and self.refs[0] and self.refs[0][1].startswith('Face') and self.required[0]=='Face' else []
            self.refs.extend([None]*(len(self.required)-len(self.refs)))
            self.angle.setVisible(self.method=='Angle')
            self.offset.setVisible(self.method=='Offset')
            for i,b in enumerate(self.selectors):b.setVisible(i<len(self.refs))
            self.activate(self.refs.index(None) if None in self.refs else 0)
        self.refresh()

    def refresh(self):
        if self.sketch:
            self.listing.clear()
            self.listing.addItems([o.Label+' · '+k for o,k in self.refs])
            self.listing.setCurrentRow(len(self.refs)-1)
        else:
            for i,r in enumerate(self.refs):
                label=r[0].Label+' · '+r[1] if r else self.w.t(KINDS[self.required[i]])
                self.selectors[i].setText(str(i+1)+'   '+label)
        self.note.setText(self.hint)
        self.preview()

    def remove(self,index):
        if index>=0:
            self.refs.pop(index)
            self.refresh()

    def candidate(self,name,point):
        obj=self.w.d.getObject(name) if name else None
        if obj not in self.sources:return
        kind=self.kind()
        choices=getattr(obj.Shape,{'Edge':'Edges','Face':'Faces','Vertex':'Vertexes'}[kind])
        v=Part.Vertex(V(*point))
        distance,i=min((e.distToShape(v)[0],i) for i,e in enumerate(choices,1))
        if distance<=self.input.cam.GetParallelScale()*28/max(1,self.input.height()):
            return obj,kind+str(i)

    def pick(self,name,point):
        ref=self.candidate(name,point)
        if not ref:
            self.info.setText(self.w.t('Click closer to the reference/اضغط أقرب للمرجع'))
            return
        if self.sketch:
            if ref in self.refs:self.refs.remove(ref)
            else:self.refs.append(ref)
        else:
            self.refs[self.active]=ref
            self.activate(self.refs.index(None) if None in self.refs else (self.active+1)%len(self.refs))
        self.refresh()

    def amount(self):
        return self.offset.value() if self.method=='Offset' else self.angle.value() if self.method=='Angle' else 0

    def render(self):
        if self.sketch:
            if not self.refs:raise ValueError(self.hint)
            f=self.sketch.Placement
            n=f.Rotation.multVec(V(0,0,1))
            for i,(obj,key) in enumerate(self.refs):
                shape=obj.Shape.getElement(key)
                self.markShape(shape,i)
                for e in shape.Edges:
                    pts=e.discretize(Deflection=.05)
                    line=[p-n*((p-f.Base).dot(n)) for p in pts]
                    if all((p-line[0]).Length<1e-6 for p in line):
                        raise ValueError(self.w.t('Edge projects to a point/الحافة بتسقط كنقطة'))
                    self.markShape(Part.makePolygon(line),i+1)
            self.info.setText(self.w.t('Linked selections/عناصر مرتبطة')+' · '+str(len(self.refs)))
            return
        for i,r in enumerate(self.refs):
            if not r:continue
            shape=r[0].Shape.getElement(r[1])
            if shape.ShapeType=='Vertex':
                self.callouts.append((shape.Point,str(i+1),i,0,20))
            else:self.markShape(shape,i)
        f=R.frame(self.method,self.refs,self.amount())
        scale=max(12,max(o.Shape.BoundBox.DiagonalLength for o,k in self.refs)*.57)
        pts=[f.multVec(V(x*scale,y*scale,0)) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
        border=Part.makePolygon(pts)
        self.drawShape(Part.Face(border),(.18,.78,1),.27)
        self.markShape(border,1)
        if self.method=='Offset':
            self.handles(f.Base,[self.offset],[f.Rotation.multVec(V(0,0,1))])
            self.dimension(f.Base,'mm',self.offset)
        if self.method=='Angle':self.dimension(f.Base,'°',self.angle)
        self.info.setText(self.w.t(MODES[self.mode.currentIndex()]))

    def toggle(self,i):self.activate(i)

    def commit(self):
        if self.sketch:self.result=R.project(self.sketch,self.refs)
        else:self.result=R.change(self.w.d,self.method,self.refs,self.amount(),self.edit,self.start.isChecked())
        self.accept()

def finish(w,result):
    w.changed(result)
    if result.TypeId==R.M.SK:w.editSketch()
    else:w.v.view('iso')

def open_panel(w,edit=None,convert=False):
    if w.pencil.active:raise ValueError(w.t('Finish the current curve first/أنهِ المنحنى الحالي الأول'))
    sketch=w.editing() if convert else None
    if convert and not sketch:
        from context_parts import convert as face
        return face(w)
    dlg=ReferencePanel(w,edit,sketch)
    if dlg.exec():finish(w,dlg.result)
