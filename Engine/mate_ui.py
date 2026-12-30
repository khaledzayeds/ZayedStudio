from PySide6 import QtWidgets as W,QtCore as C
import Part
import face_mate as F, workspace_ui, model as M

def choices(w):
    return [o for o in w.visible_objects(w.d) if o.TypeId!=M.SK and not hasattr(o,'VectorData')
            and len(o.Shape.Solids)==1 and any(isinstance(f.Surface,Part.Plane) for f in o.Shape.Faces)]

class Editor(W.QDialog):
    def __init__(self,w,objects,edit):
        super().__init__(w)
        self.w=w
        self.editName=edit.Name if edit else None
        t=w.t
        self.setWindowTitle(t('Face mate/تركيب وجهين'))
        self.setFixedWidth(304)
        lay=workspace_ui.tool_layout(self,'Mate')
        self.parts=[];self.faces=[];self.values=[]
        links=F.links(edit) if edit else None
        selected=w.item()
        if not edit and selected in objects:
            objects=[selected]+[o for o in objects if o!=selected]
        for i,title in enumerate(['Fixed part/القطعة الثابتة','Moving part/القطعة المتحركة']):
            lay.addWidget(W.QLabel(t(title)))
            part=W.QComboBox();face=W.QComboBox()
            self.parts.append(part);self.faces.append(face)
            lay.addWidget(part);lay.addWidget(face)
            for obj in ([links[i][0]] if edit else objects):
                part.addItem(obj.Label+'  ·  '+obj.Name,obj.Name)
            part.setCurrentIndex(0 if edit else i)
            part.setEnabled(not edit)
            self.fill(i,links[i][1] if edit else w.face[1] if not i and w.face else None)
            part.currentIndexChanged.connect(lambda _,i=i:self.switch(i))
            face.currentIndexChanged.connect(self.preview)
        form=W.QFormLayout();lay.addLayout(form)
        for i,(label,value) in enumerate(zip(['U · mm','V · mm','Gap · mm/فاصل مم','Rotation/دوران'],F.params(edit) if edit else [0]*4)):
            field=w.spin(value,0 if i==2 else -1e6,i==3)
            field.setKeyboardTracking(False)
            self.values.append(field);form.addRow(t(label),field)
            field.valueChanged.connect(self.preview)
        self.info=W.QLabel();self.info.setWordWrap(True);lay.addWidget(self.info)
        self.ok=w.button(lay,'Apply/تطبيق',self.accept,'action')
        w.button(lay,'Cancel/إلغاء',self.reject)
        self.preview()
    def obj(self,i):return self.w.d.getObject(self.parts[i].currentData())
    def switch(self,i):
        self.fill(i)
        self.preview()
    def fill(self,i,sub=None):
        combo=self.faces[i]
        with C.QSignalBlocker(combo):
            combo.clear()
            best=-2
            for index,f in enumerate(self.obj(i).Shape.Faces,1):
                if not isinstance(f.Surface,Part.Plane):continue
                normal=f.normalAt(0,0)
                key='Face'+str(index)
                axis=max(range(3),key=lambda n:abs(normal[n]))
                direction=('+' if normal[axis]>0 else '−')+'XYZ'[axis] if abs(normal[axis])>.9999 else '%.2f %.2f %.2f'%tuple(normal)
                combo.addItem('%s   %s   ·   %.2f mm²'%(key,direction,f.Area),key)
                score=normal.z*(-1 if i else 1)
                if score>best:best=score;combo.setCurrentIndex(combo.count()-1)
            if sub:combo.setCurrentIndex(combo.findData(sub))
    def args(self):
        return (*[(self.obj(i),self.faces[i].currentData()) for i in range(2)],[s.value() for s in self.values])
    def preview(self,*_):
        self.ok.setEnabled(False)
        base,part,values=self.args()
        try:
            mounted=F.pose(base,part,values)
            self.w.v.showResult(mounted,[self.editName or part[0].Name])
            self.info.setText(self.w.t('Opposing normals · centred on faces/اتجاهان متقابلان · مركزا الوجهين'))
            self.ok.setEnabled(True)
        except Exception as err:
            self.w.v.showResult()
            self.info.setText(str(err)[:140])

def open_editor(w,edit=None):
    objects=[] if edit else choices(w)
    if not edit and len(objects)<2:
        raise ValueError(w.t('Create two separate solids in the same part first/اعمل جسمين منفصلين في نفس الملف الأول'))
    w.v.highlightFace()
    dlg=Editor(w,objects,edit)
    dlg.move(w.mapToGlobal(C.QPoint(max(0,w.width()-dlg.width()-16),80)))
    try:
        if dlg.exec():
            obj=F.apply(*dlg.args(),edit=edit)
            w.v.showResult()
            w.changed(obj);w.ribbon(6);w.v.view('fit')
    finally:
        w.v.showResult()
        dlg.deleteLater()
