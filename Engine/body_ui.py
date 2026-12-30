from PySide6 import QtWidgets as W,QtCore as C
import model as M,body_ops as BO

LABELS={'Union':'Union/جمع','Subtract':'Subtract/طرح','Intersect':'Intersect/تقاطع'}
LABELS['Slot']='Fit slot/فتحة تعشيق'

def new(w):
    obj=BO.new(w.d)
    w.changed(obj)
    w.ribbon(1)
    w.statusBar().showMessage(w.t('Draw a closed profile for the new body/ارسم محيط مقفول للجسم الجديد'),6000)

class Editor(W.QDialog):
    def __init__(self,w,op,choices):
        super().__init__(w)
        self.w=w
        self.op=op
        self.setWindowTitle(w.t(LABELS[op]))
        self.setFixedWidth(220)
        from workspace_ui import tool_layout
        lay=tool_layout(self,'Move')
        self.boxes=[]
        for i,text in enumerate(['Target/الجسم الأساسي','Tool/الجسم الثاني']):
            lay.addWidget(W.QLabel(w.t(text)))
            box=W.QComboBox()
            for o in choices:box.addItem(o.Label,o.Name)
            box.setCurrentIndex(i)
            self.boxes.append(box)
            lay.addWidget(box)
        self.info=W.QLabel()
        if op=='Slot':
            note=W.QLabel(w.t('The overlap cuts the target. Both pieces stay in the assembly./التقاطع يقطع الجسم الأساسي والقطعتين بيفضلوا في التجميع.'))
            note.setWordWrap(True)
            lay.addWidget(note)
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        self.apply=w.button(lay,'Apply/تطبيق',self.commit,'action')
        w.button(lay,'Cancel/إلغاء',self.reject)
        for box in self.boxes:box.currentIndexChanged.connect(self.preview)
        self.preview()
    def args(self):
        return (self.op,*(self.w.d.getObject(c.currentData()) for c in self.boxes))
    def preview(self,*_):
        v=self.w.v
        v.showResult()
        self.apply.setEnabled(False)
        try:
            op,a,b=self.args()
            result=BO.preview(op,a,b)
            hide=[o.Tip.Name if o.TypeId==M.BODY else o.Name for o in (a,b)]
            v.showResult(result,hide)
            self.info.setText('%.2f mm³'%result.Volume)
            self.apply.setEnabled(True)
        except Exception as e:self.info.setText(str(e)[:180])
    def commit(self):
        self.obj=BO.combine(*self.args())
        self.accept()

def combine(w,op):
    choices=BO.available(w.d)
    if len(choices)<2:raise ValueError(w.t('Extrude two bodies first/اعمل بثق لجسمين الأول'))
    dlg=Editor(w,op,choices)
    dlg.move(w.inspector.mapToGlobal(C.QPoint(0,10)))
    try:
        if dlg.exec():w.changed(dlg.obj)
    finally:
        w.v.showResult()
        dlg.deleteLater()
