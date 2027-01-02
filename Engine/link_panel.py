"""Shared left-side editor for Design and Assembly."""
from PySide6 import QtWidgets as W
from feature_panel import PreviewPanel
from dimension_link import fields,expression,set_link
import model as M

TITLE='Link dimensions/ربط الأبعاد'

class Editor(PreviewPanel):
    def __init__(self,w,items):
        super().__init__(w)
        layout=self.setup(TITLE)
        self.items=items
        self.boxes=[]
        for text in ('Driver/البعد القائد','Target/البعد التابع'):
            layout.addWidget(W.QLabel(w.t(text)))
            box=W.QComboBox()
            box.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            for item in items:
                s,path,title,val=item
                b=M.owner(s)
                label=(b.Label+' · ' if b else '')+title+f'   {val:g} mm'
                box.addItem(label)
            self.boxes.append(box)
            layout.addWidget(box)
        self.boxes[1].setCurrentIndex(next((j for j,item in enumerate(items) if item[0]!=items[0][0]),0))
        self.ratio=w.spin(1)
        self.offset=w.spin(0,-1e6)
        for name,widget in [('Scale/النسبة',self.ratio),('Offset · mm/فرق بالمليمتر',self.offset)]:
            layout.addWidget(W.QLabel(w.t(name)))
            layout.addWidget(widget)
            widget.valueChanged.connect(self.preview)
        self.remove=W.QCheckBox(w.t('Remove expression/إزالة المعادلة'))
        layout.addWidget(self.remove)
        layout.addWidget(self.info)
        layout.addStretch()
        self.remove.toggled.connect(self.preview)
        self.boxes[1].currentIndexChanged.connect(lambda _:self.remove.setChecked(False))
        for box in self.boxes:box.currentIndexChanged.connect(self.preview)
        self.hint=w.t('Target = driver × scale + offset/التابع يساوي القائد في النسبة زائد الفرق')

    def args(self):
        return (*(self.items[b.currentIndex()] for b in self.boxes),self.ratio.value(),self.offset.value())

    def preview(self,*args):
        source,target,r,k=self.args()
        old=expression(target)
        self.remove.setEnabled(bool(old))
        if not old and self.remove.isChecked():self.remove.setChecked(False)
        removing=self.remove.isChecked()
        for widget in (self.boxes[0],self.ratio,self.offset):widget.setEnabled(not removing)
        try:
            result=target[3] if removing else source[3]*r+k
            if not removing:
                if old:raise ValueError(self.w.t('Unlink the target first/افصل البعد التابع الأول'))
                if source[0]==target[0] or source[0] in target[0].InListRecursive:
                    raise ValueError(self.w.t('Circular dependency/ارتباط دائري'))
            msg='%.4g mm  →  %.4g mm'%(target[3],result)
            self.apply.setEnabled(True)
        except ValueError as exc:
            msg=str(exc)
            self.apply.setEnabled(False)
        self.info.setText((old+'\n' if old else '')+msg)

    def commit(self):
        source,target,r,k=self.args()
        set_link(target,None if self.remove.isChecked() else source,r,k)
        self.accept()

def show(w):
    items=list(fields(w.d))
    if not items:raise ValueError(w.t('Create dimensions first/أضف أبعاد أولاً'))
    panel=Editor(w,items)
    if panel.exec():
        w.changed(panel.args()[1][0])
        w.ribbon(w.tab)
