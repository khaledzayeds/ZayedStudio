"""Artwork placement and per-contour operation assignment."""
import json
from PySide6 import QtCore as C,QtWidgets as W
import artwork as Art
from Core import vector_art
from studio_view import strokes

def read_file(w,filename,curves=False):
    # The worker only reads vectors. All Qt and CAD mutations stay on the GUI thread.
    from concurrent.futures import ThreadPoolExecutor
    busy=W.QProgressDialog(w.t('Reading paths…/جاري قراءة المسارات…'),w.t('Cancel/إلغاء'),0,0,w)
    busy.setWindowTitle('SVG · DXF')
    busy.setMinimumDuration(0)
    pool=ThreadPoolExecutor(max_workers=1)
    future=pool.submit(vector_art.read,filename,curves)
    timer=C.QTimer(busy)
    timer.timeout.connect(lambda:busy.accept() if future.done() else None)
    timer.start(60)
    try:
        if busy.exec()!=W.QDialog.Accepted:return None
        return future.result()
    finally:
        timer.stop()
        pool.shutdown(wait=False,cancel_futures=True)
        busy.deleteLater()

def editor(w,edit=None,filename=None):
    t=w.t
    if edit:
        target,names=edit.ArtFace
        sub=names[0]
        data=json.loads(edit.Design)
    else:
        if not w.face:raise ValueError(t('Select a planar board face first/اختار وش اللوح المستوي الأول'))
        name,sub=w.face
        target=w.d.getObject(name)
        if not filename:filename=W.QFileDialog.getOpenFileName(w,t('Artwork/زخرفة'),'','SVG DXF (*.svg *.dxf *.SVG *.DXF)')[0]
        if not filename:return
        data=read_file(w,filename)
        if not data:return
        face,frame=Art.support(target,sub)
        data['normal']=list(face.normalAt(0,0))
    face,frame=Art.support(target,sub)
    dlg=W.QDialog(w)
    dlg.setWindowTitle(t('Artwork/زخرفة')+' · '+data['filename'])
    dlg.setObjectName('Artwork')
    from workspace_ui import tool_layout
    layout=tool_layout(dlg,'Artwork')
    grid=W.QGridLayout()
    layout.addLayout(grid)
    fields={}
    for index,(key,label) in enumerate([('width','Width/عرض'),('height','Height/ارتفاع'),('x','X'),('y','Y'),
            ('angle','Rotation/الدوران'),('depth','Depth/عمق النقش'),('stroke','Line width/عرض النقش')]):
        spin=w.spin(data[key],-1e5 if key in ('x','y','angle') else .001,key=='angle')
        spin.setObjectName(key)
        spin.setDecimals(3)
        spin.setMaximumWidth(105)
        spin.setKeyboardTracking(False)
        fields[key]=spin
        grid.addWidget(W.QLabel(t(label)),index//2,2*(index%2))
        grid.addWidget(spin,index//2,2*(index%2)+1)
    lock=W.QCheckBox(t('Lock ratio/تثبيت النسبة'))
    lock.setChecked(True)
    grid.addWidget(lock,3,2,1,2)
    layout.addWidget(W.QLabel(t('mm from face center • red cut • blue engrave/مم من مركز الوجه • أحمر قص • أزرق نقش')))
    table=W.QTableWidget(len(data['paths']),2)
    table.setHorizontalHeaderLabels([t('Path/مسار'),t('Operation/عملية')])
    table.horizontalHeader().setSectionResizeMode(0,W.QHeaderView.Stretch)
    table.setSelectionBehavior(W.QAbstractItemView.SelectRows)
    table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
    table.setMaximumHeight(215)
    layout.addWidget(table)
    combos=[]
    for i,row in enumerate(data['paths']):
        closed=row['points'][0]==row['points'][-1]
        table.setItem(i,0,W.QTableWidgetItem(row['label']+('' if closed else t(' • Open/ • مفتوح'))))
        combo=W.QComboBox()
        for op,label in [('Cut','Cut/قص'),('Engrave','Engrave/نقش'),('Skip','Skip/تجاهل')]:
            if op!='Cut' or closed:combo.addItem(t(label),op)
        combo.setCurrentIndex(combo.findData(row['op']))
        table.setCellWidget(i,1,combo)
        combos.append(combo)
    note=W.QLabel()
    note.setWordWrap(True)
    layout.addWidget(note)
    buttons=W.QDialogButtonBox(W.QDialogButtonBox.Cancel)
    preview=buttons.addButton(t('Preview 3D/معاينة 3D'),W.QDialogButtonBox.ActionRole)
    apply=buttons.addButton(t('Apply/تطبيق'),W.QDialogButtonBox.AcceptRole)
    preview.setObjectName('Preview')
    apply.setObjectName('Apply')
    layout.addWidget(buttons)
    actors=[]
    v=w.v
    v.highlightFace()
    camera=v.cam.NewInstance()
    camera.DeepCopy(v.cam)
    cache={}
    def clear():
        for actor in actors:v.r.RemoveActor(actor)
        actors.clear()
        if v.solidPreview:
            v.cam.DeepCopy(camera)
            v.showResult()
    def redraw(*args):
        clear()
        note.clear()
        for key,spin in fields.items():data[key]=spin.value()
        for row,combo in zip(data['paths'],combos):row['op']=combo.currentData()
        lines={'Cut':[],'Engrave':[],'Selected':[]}
        active=[i for i,c in enumerate(combos) if c.currentData()!='Skip']
        for i,(op,pts) in zip(active,Art.paths(data)):
            pts=[tuple(frame.multVec(Art.V(x,y,.07))) for x,y in pts]
            lines[op].append(pts)
            if i==table.currentRow():lines['Selected'].append(pts)
        for key,color in [('Selected',(1,.82,.25)),('Cut',(1,.26,.16)),('Engrave',(.26,.75,1))]:
            if not lines[key]:continue
            actor=strokes(lines[key],color)
            actor.GetProperty().SetLineWidth(7 if key=='Selected' else 3)
            actor.PickableOff()
            actors.append(actor)
            v.r.AddActor(actor)
        v.draw()
    def changed(key):
        if lock.isChecked() and key in ('width','height'):
            other='height' if key=='width' else 'width'
            spin=fields[other]
            with C.QSignalBlocker(spin):spin.setValue(fields[key].value()*data[other]/data[key])
        redraw()
    def show(commit):
        try:
            redraw()
            key=json.dumps(data)
            if key not in cache:
                cache.clear()
                cache[key]=Art.build(target,sub,data)
            shape=cache[key]
            if commit:
                obj=Art.apply(target,sub,data,edit,shape)
                dlg.accept()
                w.changed(obj)
            else:
                clear()
                v.cam.SetFocalPoint(*frame.Base)
                v.cam.SetPosition(*frame.multVec(Art.V(55,-70,110)))
                v.cam.SetViewUp(*frame.Rotation.multVec(Art.V(0,1,0)))
                v.cam.OrthogonalizeViewUp()
                v.r.ResetCamera(v.bounds)
                v.showResult(shape,[(edit or target).Name])
                note.setText('%.3f mm³'%shape.Volume)
        except Exception as exc:note.setText(str(exc)[:230])
    for key,spin in fields.items():spin.valueChanged.connect(lambda _,k=key:changed(k))
    for combo in combos:combo.currentIndexChanged.connect(redraw)
    table.currentCellChanged.connect(redraw)
    preview.clicked.connect(lambda:show(False))
    apply.clicked.connect(lambda:show(True))
    buttons.rejected.connect(dlg.reject)
    try:
        dlg.move(w.mapToGlobal(C.QPoint(8,105)))
        redraw()
        dlg.exec()
    finally:
        clear()
        dlg.deleteLater()
        v.draw()
