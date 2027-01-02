from PySide6 import QtWidgets as W,QtCore as C
import axle_mate as F, workspace_ui, model as M

def choices(w):
    return [o for o in w.visible_objects(w.d) if o.TypeId!=M.SK and not hasattr(o,'VectorData')
            and len(o.Shape.Solids)==1 and F.circles(F.source_of(o))]

class Editor(W.QDialog):
    def __init__(self,w,objects,view,joint):
        super().__init__(w)
        self.w=w
        t=w.t
        self.setWindowTitle(t('Axle in hole/محور في فتحة'))
        self.setFixedWidth(320)
        lay=workspace_ui.tool_layout(self,'Mate')
        self.parts=[];self.edges=[]
        refs=(joint.Reference1,joint.Reference2) if joint else None
        for i,title in enumerate(['Fixed part/القطعة الثابتة','Moving part/القطعة المتحركة']):
            lay.addWidget(W.QLabel(t(title)))
            part=W.QComboBox();edge=W.QComboBox()
            self.parts.append(part);self.edges.append(edge)
            lay.addWidget(part);lay.addWidget(edge)
            if joint:
                shown=F.view_of(w.d,refs[i][0]) or refs[i][0].LinkedObject
                items=[shown]
            else:items=objects
            for obj in items:part.addItem(obj.Label+'  ·  '+obj.Name,obj.Name)
            part.setCurrentIndex(0 if joint else i)
            part.setEnabled(not joint)
            self.fill(i,refs[i][1][0] if joint else None)
            part.currentIndexChanged.connect(lambda _,i=i:self.fill(i))
        form=W.QFormLayout();lay.addLayout(form)
        self.gap=w.spin(joint.Gap if joint else 0,0)
        form.addRow(t('Gap · mm/فاصل مم'),self.gap)
        self.flip=W.QCheckBox(t('Flip side/اقلب الوش'))
        self.flip.setChecked(bool(joint and joint.Flip))
        lay.addWidget(self.flip)
        self.ok=w.button(lay,'Apply/تطبيق',self.accept,'action')
        w.button(lay,'Cancel/إلغاء',self.reject)
    def obj(self,i):return self.w.d.getObject(self.parts[i].currentData())
    def fill(self,i,sub=None):
        combo=self.edges[i];combo.clear()
        for name,radius,at in F.circles(F.source_of(self.obj(i))):
            combo.addItem('Ø%.2f   @ %.1f, %.1f, %.1f   %s'%(2*radius,at.x,at.y,at.z,name),name)
        if sub:combo.setCurrentIndex(combo.findData(sub))
    def args(self):
        return (self.obj(0),self.edges[0].currentData(),self.obj(1),self.edges[1].currentData(),
                self.gap.value(),self.flip.isChecked())

def open_editor(w,view=None,joint=None):
    objects=[] if joint else choices(w)
    if not joint and len(objects)<2:
        raise ValueError(w.t('Create two parts with round holes first/اعمل قطعتين فيهم فتحات دائرية الأول'))
    w.v.highlightFace()
    dlg=Editor(w,objects,view,joint)
    dlg.move(w.mapToGlobal(C.QPoint(max(0,w.width()-dlg.width()-16),80)))
    try:
        if dlg.exec():
            obj=F.apply(*dlg.args(),edit=joint)
            w.changed(obj);w.ribbon(6);w.v.view('fit')
    finally:
        dlg.deleteLater()
