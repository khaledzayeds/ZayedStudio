"""Pick a tab tip and the outer surface beside the opening it mates with."""
from PySide6 import QtWidgets as W
import FreeCAD as A, Part
import face_ops,slot_mate as S
from feature_panel import PickPanel
from studio_activity import busy

TITLE='Slot mate/تركيب لسان في فتحة'

class Editor(PickPanel):
    def __init__(self,w,edit=None):
        super().__init__(w)
        lay=self.setup(TITLE)
        self.edit=edit
        self.refs=[None,None]
        self.rim=None
        self.index=face_ops.FaceIndex()
        self.hint=w.t('Pick the end of a tab, then the outer face beside the slot · Middle drag to orbit/اختار نهاية اللسان ثم الوش الخارجي جنب الفتحة · اسحب بالبكرة للدوران')
        self.labels=[]
        for label in ('1   Tab end/١   طرف اللسان','2   Beside slot/٢   بجانب الفتحة'):
            self.selector(lay,label)
            text=W.QLabel('—')
            text.setWordWrap(True)
            lay.addWidget(text)
            self.labels.append(text)
        self.which=W.QComboBox()
        self.which.addItems([w.t('Move slotted part/حرّك اللوح صاحب الفتحة'),w.t('Move tab/حرّك قطعة اللسان')])
        self.which.setEnabled(not edit)
        lay.addWidget(self.which)
        self.flip=W.QCheckBox(w.t('Flip 180°/اعكس ١٨٠°'))
        lay.addWidget(self.flip)
        form=W.QFormLayout()
        lay.addLayout(form)
        self.offset=w.spin(0)
        self.minimum=w.spin(0,0)
        self.press=w.spin(0,0)
        for field,label in [(self.offset,'Protrusion/بروز'),(self.minimum,'Min. gap/أقل خلوص'),
                            (self.press,'Side limit/حد الضغط الجانبي')]:
            field.setSuffix(' mm')
            field.setKeyboardTracking(False)
            form.addRow(w.t(label),field)
        note=W.QLabel(w.t('Zero aligns the tab tip with the exit face. Gap is total per dimension./الصفر يحاذي الطرف بوش الخروج. الخلوص إجمالي لكل بُعد.'))
        note.setWordWrap(True)
        lay.addWidget(note)
        if edit:
            tip,slot,self.rim,move,flip,offset,gap,press=S.inputs(edit)
            self.refs=[tip,slot]
            self.sources=[tip[0],slot[0]]
            self.which.setCurrentIndex(int(not move))
            self.flip.setChecked(flip)
            self.offset.setValue(offset)
            self.minimum.setValue(gap)
            self.press.setValue(press)
        self.which.currentIndexChanged.connect(self.queue)
        self.flip.toggled.connect(self.queue)
        self.offset.valueChanged.connect(self.queue)
        self.minimum.valueChanged.connect(self.queue)
        self.press.valueChanged.connect(self.queue)

    def pick(self,name,point):
        if not name:return
        obj=self.w.d.getObject(name)
        i=self.active
        if self.edit and obj!=self.sources[i]:
            self.info.setText(self.w.t('Keep the original pair/احتفظ بنفس القطعتين'))
            return
        self.refs[i]=None
        self.labels[i].setText('—')
        try:
            self.index.prism=None
            key=face_ops.nearest(obj,point,self.index)
            face=obj.Shape.getElement(key)
            if i==0:S.rectangle(obj,face,face.OuterWire)
            else:
                vertex=Part.Vertex(A.Vector(*point))
                options=list(S.openings(obj,key))
                if not options:raise ValueError(self.w.t('Pick the outside face beside a rectangular hole/اختار الوش الخارجي جنب فتحة مستطيلة'))
                wire=min(options,key=lambda r:r[0].distToShape(vertex)[0])[0]
                self.rim=S.rim_name(obj,wire)
            self.refs[i]=(obj,key)
            self.activate(1-i)
            self.preview()
        except Exception as exc:
            self.preview()
            self.info.setText(str(exc))

    def args(self):
        return (*self.refs,self.rim,self.which.currentIndex()==0,self.flip.isChecked(),
                self.offset.value(),self.minimum.value(),self.press.value())

    @busy('Checking slot fit/فحص خلوص اللسان')
    def render(self):
        for i,ref in enumerate(self.refs):
            if not ref:continue
            obj,key=ref
            self.labels[i].setText(obj.Label+' · '+key+(' · '+self.rim if i else ''))
            if i:
                edge=obj.Shape.getElement(self.rim)
                wire=next(r[0] for r in S.openings(obj,key) if any(e.isSame(edge) for e in r[0].Edges))
                if not all(self.refs) or self.which.currentIndex()==1:self.markShape(wire,1)
            elif not all(self.refs) or self.which.currentIndex()==0:
                self.markShape(obj.Shape.getElement(key),0,True)
        if not all(self.refs):
            self.input.draw()
            raise ValueError(self.hint)
        shape,gaps,vol,reach=S.solve(*self.args())
        self.input.showResult(shape)
        if self.which.currentIndex()==1:
            self.markShape(shape.getElement(self.refs[0][1]),0,True)
        else:
            self.markShape(shape.getElement(self.rim),1)
        self.ghost([self.refs[1-self.which.currentIndex()][0].Name])
        self.info.setText(self.w.t('Gap/خلوص')+' %.4f × %.4f mm'%gaps+'\n'+
                          self.w.t('Overlap/تداخل')+f' {vol:.6g} mm³'+
                          ('\n'+self.w.t('Press · test first/ضغط · جرّب عينة')+f' {reach:.4f} mm' if reach else ''))

    @busy('Solving slot/تركيب اللسان')
    def commit(self):
        self.result=S.apply(*self.args(),edit=self.edit)
        self.accept()

def show(w,edit=None):
    if w.v.mode or w.pencil.active:raise ValueError(w.t('Finish drawing first/أنه الرسم الأول'))
    w.v.highlightFace()
    dlg=Editor(w,edit)
    if dlg.exec():
        w.changed(dlg.result)
        w.ribbon(6)
        w.v.view('fit')
