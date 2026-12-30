from PySide6 import QtWidgets as W
import face_ops as O
from feature_panel import PreviewPanel

class Depth(PreviewPanel):
    def __init__(self,w,s,cut):
        super().__init__(w)
        self.s=s
        self.cut=cut
        self.target=O.base(s)
        lay=self.setup('Cut/قطع' if cut else 'Extrude/بثق')
        self.ok=self.apply
        lay.addWidget(W.QLabel(w.t('Depth · mm/العمق بالمليمتر')))
        self.length=w.spin(5 if cut else 10,.01)
        lay.addWidget(self.length)
        self.flip=W.QCheckBox(w.t('Reverse/عكس الاتجاه'))
        self.all=W.QCheckBox(w.t('Through all/نافذ بالكامل'))
        lay.addWidget(self.flip)
        if cut:lay.addWidget(self.all)
        lay.addWidget(self.info)
        lay.addStretch()
        for signal in (self.length.valueChanged,self.flip.toggled,self.all.toggled):signal.connect(self.queue)
        self.all.toggled.connect(self.length.setDisabled)

    def showEvent(self,event):
        super().showEvent(event)
        self.length.setFocus()
        self.length.selectAll()

    def params(self):
        return self.length.value(),self.flip.isChecked(),self.all.isChecked()

    def render(self):
        self.result=O.shape(self.s,self.target,self.cut,*self.params())
        hide=[self.s.Name]
        if self.target:hide.append(self.target.Name)
        self.w.v.showResult(self.result,hide)
        self.dimension(self.s.Shape.BoundBox.Center,self.w.t('Depth/عمق'),self.length)
        self.info.setText(self.w.t('Result/حجم الناتج')+'  %.2f mm³'%self.result.Volume)

    def commit(self):self.accept()
