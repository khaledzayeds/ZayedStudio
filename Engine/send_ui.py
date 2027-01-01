"""Send independent PartDesign bodies to the current document's assembly."""
from PySide6 import QtWidgets as W
from feature_panel import PreviewPanel
import body_ops
import component_motion as CM
import model as M

TITLE='Send to Assembly/إرسال للتجميع'

def candidates(d):
    return [b for b in body_ops.available(d) if b.TypeId==M.BODY and b.Tip and len(b.Shape.Solids)==1]

class Send(PreviewPanel):
    def __init__(self,w,bodies):
        super().__init__(w)
        layout=self.setup(TITLE)
        self.mode=W.QComboBox()
        for key in ('Separate components/مكونات مستقلة','Rigid group/مجموعة ثابتة'):
            self.mode.addItem(w.t(key))
        layout.addWidget(self.mode)
        self.checks={}
        row=W.QHBoxLayout()
        layout.addLayout(row)
        for label,on in [('All/الكل',True),('None/إلغاء التحديد',False)]:
            w.button(row,label,lambda on=on:self.select(on))
        for b in bodies:
            check=W.QCheckBox(b.Label+' · '+b.Tip.Label)
            check.setChecked(True)
            layout.addWidget(check)
            self.checks[b]=check
            check.toggled.connect(self.preview)
        layout.addWidget(self.info)
        layout.addStretch()
        self.mode.currentIndexChanged.connect(self.preview)
        self.hint=w.t('Click solids to toggle selection. Source bodies remain linked./اضغط على المجسم لتغيير اختياره. الأجسام تظل مرتبطة بالمصدر.')

    def select(self,on):
        for box in self.checks.values():box.setChecked(on)

    def pick(self,name,point):
        for b,box in self.checks.items():
            if name in (b.Name,b.Tip.Name):box.toggle()

    def selected(self):
        return [b for b,box in self.checks.items() if box.isChecked()]

    def preview(self,*args):
        parts=self.selected()
        rigid=self.mode.currentIndex()==1
        self.apply.setEnabled(len(parts)>int(rigid))
        msg=self.w.t('Linked in this file/مرتبطة داخل الملف')
        if rigid:
            msg=(self.w.t('Leader/القائد')+' · '+parts[0].Label if len(parts)>1 else
                 self.w.t('Select at least two bodies/اختر جسمين على الأقل'))
        self.info.setText(str(len(parts))+'   '+msg)

    def commit(self):
        self.result=CM.send(self.selected(),self.mode.currentIndex()==1)
        self.accept()

def open_panel(w):
    if w.editing() or w.pencil.active or w.v.mode:
        raise ValueError(w.t('Finish sketch first/أنهِ الاسكتش أولًا'))
    bodies=candidates(w.d)
    if not bodies:
        w.ribbon(6)
        w.statusBar().showMessage(w.t('No new independent bodies/لا توجد أجسام مستقلة جديدة'),5000)
        return
    panel=Send(w,bodies)
    if panel.exec():
        w.changed(panel.result[0])
        w.ribbon(6)
        w.v.view('fit')
