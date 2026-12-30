from PySide6 import QtWidgets as W,QtCore as C
import body_ops as BO

LABELS={'Union':'Union/جمع','Subtract':'Subtract/طرح','Intersect':'Intersect/تقاطع'}
LABELS['Slot']='Fit slot/فتحة تعشيق'

def new(w):
    obj=BO.new(w.d)
    w.changed(obj)
    w.ribbon(1)
    w.statusBar().showMessage(w.t('Draw a closed profile for the new body/ارسم محيط مقفول للجسم الجديد'),6000)

from feature_panel import PickPanel

class Editor(PickPanel):
    def __init__(self,w,op,choices):
        super().__init__(w)
        self.w=w
        self.op=op
        lay=self.setup(LABELS[op])
        self.sources=choices
        self.hint=w.t('Pick the target then the tool/اختار الجسم الأساسي ثم الجسم الثاني')
        self.boxes=[]
        for i,text in enumerate(['Target/الجسم الأساسي','Tool/الجسم الثاني']):
            self.selector(lay,text)
            box=W.QComboBox()
            for o in choices:box.addItem(o.Label,o.Name)
            box.setCurrentIndex(i)
            self.boxes.append(box)
            lay.addWidget(box)
        if op=='Slot':
            note=W.QLabel(w.t('The overlap cuts the target. Both pieces stay in the assembly./التقاطع يقطع الجسم الأساسي والقطعتين بيفضلوا في التجميع.'))
            note.setWordWrap(True)
            lay.addWidget(note)
        for box in self.boxes:box.currentIndexChanged.connect(self.preview)
    def args(self):
        return (self.op,*(self.w.d.getObject(c.currentData()) for c in self.boxes))
    def pick(self,name,point):
        i=self.active
        index=self.boxes[i].findData(name)
        if index<0:return
        self.swapIfNeeded(self.boxes,i,name)
        with C.QSignalBlocker(self.boxes[i]):self.boxes[i].setCurrentIndex(index)
        self.activate(1-i)
        self.preview()

    def render(self):
        op,a,b=self.args()
        for i,obj in enumerate((a,b)):self.markShape(obj.Shape,i)
        result=BO.preview(op,a,b)
        self.ghost([a.Name,b.Name])
        for item,_ in self.original:item.GetProperty().SetOpacity(.21)
        self.drawShape(result,(.4,.82,.92),.8)
        self.info.setText('%.2f mm³'%result.Volume)

    def commit(self):
        self.obj=BO.combine(*self.args())
        self.accept()

def combine(w,op):
    choices=BO.available(w.d)
    if len(choices)<2:raise ValueError(w.t('Extrude two bodies first/اعمل بثق لجسمين الأول'))
    dlg=Editor(w,op,choices)
    if dlg.exec():w.changed(dlg.obj)
