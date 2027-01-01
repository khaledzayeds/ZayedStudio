"""Arrange independent profiles at their sketch origins before extrusion."""
import json
from PySide6 import QtWidgets as W, QtCore as C, QtGui as G
import vector_panels as P
from feature_panel import PickPanel
from studio_view import actor,strokes
from vtkmodules.vtkCommonMath import vtkMatrix4x4
import vector_display
from studio_activity import busy

def icon(data):
    image=G.QPixmap(100,88)
    image.fill(C.Qt.transparent)
    w,h=data['width'],data['height']
    scale=min(94/w,82/h)
    path=G.QPainterPath()
    for row in data['paths']:
        for i,(x,y) in enumerate(row['points']):
            (path.lineTo if i else path.moveTo)(50+x*w*scale,44-y*h*scale)
        path.closeSubpath()
    painter=G.QPainter(image)
    painter.setRenderHint(G.QPainter.Antialiasing)
    painter.fillPath(path,G.QColor('#e5bc82'))
    painter.end()
    return G.QIcon(image)


class Panels(PickPanel):
    def __init__(self,w,parts,edit=None):
        super().__init__(w)
        t=w.t
        self.edit=edit
        lay=self.setup('Place panel/موضع اللوح' if edit else 'Panels from drawing/ألواح من رسم')
        self.hint=t('Click a panel • drag a coloured arrow • Shift rounds to mm/اختار اللوح واسحب السهم الملون • Shift للتقريب')
        self.first=True
        self.rows=[]
        self.meshes=[]
        self.lines=[]
        self.summary=W.QLabel()
        self.summary.setWordWrap(True)
        count=sum(len(p.get('scores',[])) for p in parts)
        if count:
            self.summary.setText(f"{len(parts)} "+t('panels/لوح')+f" · {sum(len(p['paths'])-1 for p in parts)} "+t('holes/فتحة')+
                f" · {count} ENGRAVE\n"+t('Blue lines are scores. Check open paths before Apply./الأزرق تحزيز. راجع الخطوط المفتوحة قبل التطبيق.'))
            lay.addWidget(self.summary)
        self.existing=[o for o in edit.InList if P.V.feature(o)] if edit else []
        self.thickness=w.spin(self.existing[0].Depth.Value if self.existing else 3,.01)
        self.wood=W.QCheckBox(t('Birch/خشب بتولا'))
        if not edit:
            lay.addWidget(W.QLabel(t('Thickness · mm/السمك مم')))
            lay.addWidget(self.thickness)
            lay.addWidget(self.wood)
        self.thickness.valueChanged.connect(self.queue)
        self.parts=W.QComboBox()
        self.parts.setIconSize(C.QSize(44,38))
        self.parts.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        lay.addWidget(self.parts)
        self.stack=W.QStackedWidget()
        lay.addWidget(self.stack)
        for i,data in enumerate(parts):
            name=edit.Label if edit else 'Panel %02d'%(i+1)
            self.parts.addItem(icon(data),name)
            page=W.QWidget()
            form=W.QFormLayout(page)
            form.setContentsMargins(0,4,0,4)
            self.stack.addWidget(page)
            label=W.QLineEdit(name)
            label.setReadOnly(bool(edit))
            label.textChanged.connect(lambda value,index=i:self.parts.setItemText(index,value))
            plane=W.QComboBox()
            plane.addItems(['XY','XZ','YZ'])
            plane.setCurrentText(edit.VectorPlane if edit else 'XY')
            plane.currentIndexChanged.connect(self.queue)
            form.addRow(t('Part/قطعة'),label)
            form.addRow(t('Plane/مستوى'),plane)
            coords=P.M.plane_frame(plane.currentText()).multVec(P.A.Vector(data['x'],data['y'],edit.PlaneOffset if edit else 0))
            fields=[]
            for key,value in zip(('X','Y','Z','Z °','X °','Y °'),(*coords,data['angle'],*data.get('tilt',(0,0)))):
                field=w.spin(0)
                field.setDecimals(6)
                field.setValue(value)
                field.valueChanged.connect(self.queue)
                form.addRow(key,field)
                fields.append(field)
            self.rows.append((data,label,plane,fields))
        self.parts.currentIndexChanged.connect(self.stack.setCurrentIndex)
        self.parts.currentIndexChanged.connect(self.preview)
        self.sources=[o for o in w.visible_objects(w.d) if o!=edit and o not in self.existing]

    def values(self):
        return [(dict(data,tilt=[f.value() for f in fields[4:]]),label.text(),plane.currentText(),tuple(f.value() for f in fields[:3]),fields[3].value())
                for data,label,plane,fields in self.rows]

    def fitAll(self):
        self.preview()
        self.frameView('fit')

    def pick(self,name,point):
        if name.startswith('@panel'):
            self.parts.setCurrentIndex(int(name[6:]))

    def render(self):
        selected=self.parts.currentIndex()
        if not self.meshes:
            meshes=[]
            lines=[]
            for data,_,_,_ in self.rows:
                local=dict(data,x=0,y=0,angle=0)
                poly=P.V.region(local)
                pts,cells=vector_display.mesh(poly,P.A.Placement(),1)
                meshes.append(actor(pts,cells,(1,.7,.3)))
                lines.append(strokes([[(x,y,1.003) for x,y in path] for path in P.scores(local)],(.05,.23,.92))
                             if data.get('scores') else None)
            self.meshes=meshes
            self.lines=lines
        for i,(data,_,plane,point,angle) in enumerate(self.values()):
            item=self.meshes[i]
            rot=P.M.plane_frame(plane).Rotation.multiply(P.V.panel_rotation(data['tilt']))
            rot=rot.multiply(P.A.Rotation(P.A.Vector(0,0,1),angle))
            mat=vtkMatrix4x4()
            mat.DeepCopy(P.A.Placement(P.A.Vector(*point),rot).toMatrix().A)
            item.SetUserMatrix(mat)
            item.SetScale(1,1,self.thickness.value())
            item.GetProperty().SetColor(*((1,.65,.2) if i==selected else (.27,.76,.8)))
            self.input.items[item]='@panel'+str(i)
            self.input.r.AddActor(item)
            self.overlays.append(item)
            line=self.lines[i]
            if line:
                line.SetUserMatrix(mat)
                line.SetScale(1,1,self.thickness.value())
                line.PickableOff()
                line.GetProperty().SetLineWidth(2)
                self.input.r.AddActor(line)
                self.overlays.append(line)
        if self.first:
            self.frameView('fit')
            self.first=False
        data,_,_,fields=self.rows[selected]
        self.handles(P.A.Vector(*(f.value() for f in fields[:3])),fields[:3])
        self.info.setText('%d / %d    ·    %.2f × %.2f mm'%(selected+1,len(self.rows),data['width'],data['height']))
        if data.get('scores'):self.info.setText(self.info.text()+f" · {len(data['scores'])} ENGRAVE")

    @busy('Building panels/إنشاء الألواح')
    def commit(self):
        W.QApplication.setOverrideCursor(C.Qt.WaitCursor)
        try:
            if self.edit:
                data,_,plane,point,angle=self.values()[0]
                P.relocate(self.edit,plane,point,angle,data['tilt'])
                self.target=self.edit
            else:
                self.target=P.make(self.w.d,self.values(),self.thickness.value(),self.wood.isChecked())[-1]
        finally:W.QApplication.restoreOverrideCursor()
        self.accept()

def show(w,edit=None):
    if edit:
        parts=[json.loads(edit.VectorData)]
    else:
        name=W.QFileDialog.getOpenFileName(w,'DXF · SVG','','Profiles (*.svg *.dxf *.SVG *.DXF)')[0]
        if not name:return
        parts=P.read(name)
    dlg=Panels(w,parts,edit)
    if dlg.exec():
        w.changed(dlg.target)
        w.v.view('iso')
