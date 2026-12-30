from PySide6 import QtCore as C, QtWidgets as W
import face_ops as O
class Depth(W.QDialog):
    def __init__(self,w,s,cut):
        super().__init__(w)
        self.w=w;self.s=s;self.cut=cut;self.target=O.base(s)
        self.setWindowTitle(w.t('Cut/قطع' if cut else 'Extrude/بثق'))
        self.setLayoutDirection(C.Qt.RightToLeft if w.ar else C.Qt.LeftToRight)
        self.setFixedWidth(225)
        from workspace_ui import tool_layout
        lay=tool_layout(self,'Cut' if cut else 'Extrude')
        lay.addWidget(W.QLabel(w.t('Preview depth · mm/معاينة العمق بالمليمتر')))
        self.length=w.spin(5 if cut else 10,.01)
        lay.addWidget(self.length)
        self.flip=W.QCheckBox(w.t('Reverse/عكس الاتجاه'))
        self.all=W.QCheckBox(w.t('Through all/نافذ بالكامل'))
        lay.addWidget(self.flip)
        if cut:lay.addWidget(self.all)
        self.info=W.QLabel();self.info.setWordWrap(True);lay.addWidget(self.info)
        self.ok=w.button(lay,'Apply/تطبيق',self.accept,'action')
        w.button(lay,'Cancel/إلغاء',self.reject)
        self.delay=C.QTimer(self);self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.render)
        for signal in (self.length.valueChanged,self.flip.toggled,self.all.toggled):signal.connect(self.wait)
        self.render()
    def showEvent(self,event):
        super().showEvent(event)
        p=self.w.inspector.mapToGlobal(C.QPoint(0,25))
        self.move(p)
        self.length.setFocus();self.length.selectAll()
    def wait(self,*args):
        self.length.setEnabled(not self.all.isChecked())
        self.ok.setEnabled(False);self.delay.start(90)
    def params(self):
        return self.length.value(),self.flip.isChecked(),self.all.isChecked()
    def render(self):
        try:
            self.result=O.shape(self.s,self.target,self.cut,*self.params())
            hide=[self.s.Name]
            if self.target:hide.append(self.target.Name)
            self.w.v.showResult(self.result,hide)
            self.info.setText(self.w.t('Result/حجم الناتج')+'  %.2f mm³'%self.result.Volume)
            self.ok.setEnabled(True)
        except Exception as e:
            self.w.v.showResult()
            self.info.setText(str(e)[:160]);self.ok.setEnabled(False)
    def done(self,result):
        self.delay.stop();self.w.v.showResult();super().done(result)
