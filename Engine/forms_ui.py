import FreeCAD as App
if App.GuiUp:
    from PySide import QtCore as C, QtWidgets as W
    import FreeCADGui as Gui
else:
    from PySide6 import QtCore as C, QtWidgets as W
import zayed_forms as F, model as M
V=App.Vector
names={'Loft':'وصل مقاطع','Sweep':'مسح','Revolve':'دوران','Spline 3D':'سبلاين ثلاثي','Polyline 3D':'خطوط ثلاثية','Bezier':'بيزيه','Surface loft':'وصل سطحي','Surface sweep':'مسح سطحي','Planar face':'سطح مستو','Ruled surface':'سطح مسطر'}
live={24:['Loft','Sweep','Revolve','Move section','Loft example'],25:list(F.CURVES)+['Edit points'],6:['Loft','Sweep','Ruled surface','Planar face']}
names['Thicken']='إضافة سمك'
names.update({'Guided patch':'سطح موجّه','Round sweep':'مسح دائري'})
def title(z,mode):return z.t(mode+'/'+names[mode])
def select(z,o):
    Gui.Selection.clearSelection()
    z.selected=o.Name
    z.sync()
    z.iso()
def example(z):
    d=z.new()
    refs=[]
    for i,(x,y,r,h) in enumerate([(55,55,78,0),(60,55,122,36),(48,55,72,91),(42,55,47,139),(52,55,76,174)]):
        s=M.sketch(d)
        with M.transaction(d,'Section'):M.profile(s,'circle',(x,y,r))
        F.move(s,V(0,0,h))
        refs.append(s)
    o=F.change(d,'Loft',refs)
    z.ribbon(24)
    select(z,o)
    return o
def combo(z,options,current):
    b=W.QComboBox()
    for s in options:b.addItem(s.Label+'   ['+s.Name+']',s.Name)
    if current:b.setCurrentIndex(b.findData(current.Name))
    return b
class FormDialog(W.QDialog):
    def __init__(self,z,mode,obj=None):
        super().__init__(z.win)
        self.z=z
        self.doc=z.doc()
        self.mode=mode
        self.obj=obj
        self.resultObject=None
        self.setWindowTitle(title(z,mode))
        self.setMinimumWidth(465)
        self.setLayoutDirection(C.Qt.RightToLeft if z.ar else C.Qt.LeftToRight)
        if App.GuiUp:lay=W.QVBoxLayout(self)
        else:
            from workspace_ui import tool_layout
            lay=tool_layout(self,mode)
        msg='Choose sections in order. Move sketches to different heights first./رتّب المقاطع بعد نقل الاسكتشات لارتفاعات مختلفة.'
        if mode in F.CURVES:msg='One point per row in mm. Enter three numbers X Y Z./كل سطر نقطة بالمليمتر. اكتب ثلاثة أرقام بالترتيب X Y Z.'
        elif mode in F.SWEEPS:msg='First profile, then path. Start the path at the profile center, normal to it./المقطع أولا ثم المسار. ابدأ المسار من مركز المقطع عموديًا عليه.'
        elif mode=='Revolve':msg='Closed section on one side of a global axis in its plane./مقطع مغلق على جانب واحد من محور عام في مستوى الرسم.'
        elif mode=='Planar face':msg='Choose a closed planar profile./اختار محيط مغلق في مستوى واحد.'
        tip=W.QLabel(z.t(msg));tip.setWordWrap(True);lay.addWidget(tip)
        self.options=[o for o in self.doc.Objects if F.source(o) and not o.Shape.isNull()]
        self.picks=[]
        if mode in F.CURVES:
            self.coords=W.QPlainTextEdit()
            self.coords.setLayoutDirection(C.Qt.LeftToRight)
            self.coords.setPlainText('\n'.join(' '.join(format(v,'.12g') for v in (p.x,p.y,p.z)) for p in obj.Points) if obj else '60 40 0\n60 40 35\n75 40 75\n110 60 120')
            lay.addWidget(self.coords)
            self.closed=W.QCheckBox(z.t('Closed/مغلق'))
            self.closed.setChecked(bool(obj and obj.Closed));lay.addWidget(self.closed)
        else:
            needed=2 if mode in F.LOFTS+F.SWEEPS else 1
            if len(self.options)<needed:raise ValueError(z.t('Create more sketches or curves first/أنشئ المقاطع أو المنحنيات المطلوبة الأول')+'  ('+str(needed)+')')
            self.rows=W.QVBoxLayout()
            lay.addLayout(self.rows)
            refs=list(obj.Sources) if obj else self.options[:needed]
            if not obj and needed==1 and z.item() in self.options:refs=[z.item()]
            for s in refs:self.append(s)
            if mode in ('Loft','Surface loft'):
                acts=W.QHBoxLayout()
                lay.addLayout(acts)
                add=W.QPushButton(z.t('+ Section/+ مقطع'));acts.addWidget(add)
                add.clicked.connect(lambda:self.append(None))
                rem=W.QPushButton(z.t('Remove last/حذف الأخير'));acts.addWidget(rem)
                rem.clicked.connect(self.pop)
                self.straight=W.QCheckBox(z.t('Straight between sections/وصل مستقيم بين المقاطع'))
                self.straight.setChecked(bool(obj and obj.Straight))
                lay.addWidget(self.straight)
            if mode=='Revolve':
                form=W.QFormLayout();lay.addLayout(form)
                self.axis=W.QComboBox();self.axis.addItems(['X','Y','Z'])
                self.axis.setCurrentText(obj.Axis if obj else 'Y')
                self.angle=z.spin(obj.Degrees if obj else 360,.01,True)
                self.angle.setMaximum(360)
                form.addRow(z.t('Axis/المحور'),self.axis);form.addRow(z.t('Angle/الزاوية'),self.angle)
        self.warning=W.QLabel();self.warning.setStyleSheet('color:#ffbb88');self.warning.setWordWrap(True)
        lay.addWidget(self.warning)
        self.ok=W.QPushButton(z.t('Apply/تطبيق'))
        self.ok.setObjectName('action')
        self.ok.setDefault(True);self.ok.clicked.connect(self.submit)
        lay.addWidget(self.ok)
    def append(self,s):
        i=len(self.picks)
        if i>=len(self.options):return
        b=combo(self.z,self.options,s or self.options[i])
        self.rows.addWidget(b);self.picks.append(b)
    def pop(self):
        if len(self.picks)>2:
            b=self.picks.pop();self.rows.removeWidget(b);b.deleteLater()
    def submit(self):
        try:
            args={}
            if self.mode in F.CURVES:
                pts=[]
                for line in self.coords.toPlainText().splitlines():
                    if not line.strip():continue
                    x,y,z=map(float,line.replace(',',' ').split())
                    if not all(abs(n)<1e6 for n in (x,y,z)):raise ValueError('XYZ')
                    pts.append(V(x,y,z))
                args.update(points=pts,closed=self.closed.isChecked())
            else:
                args['refs']=[self.doc.getObject(b.currentData()) for b in self.picks]
                if self.mode=='Revolve':args.update(axis=self.axis.currentText(),angle=self.angle.value())
                if self.mode in ('Loft','Surface loft'):args['ruled']=self.straight.isChecked()
            self.resultObject=F.change(self.doc,self.mode,obj=self.obj,**args)
            self.accept()
        except Exception as ex:self.warning.setText(str(ex)[:260])
def command(z,n,obj=None):
    import box_ui, zayed_sheet
    z.outside()
    if n=='Loft example':return example(z)
    d=z.doc()
    if box_ui.isbox(d) or zayed_sheet.sheet(d):raise ValueError(z.t('Start a new part/ابدأ بارت جديد'))
    if n=='Move section':
        s=z.item()
        if not s or s.TypeId!=M.SK:raise ValueError(z.t('Select a sketch in the tree/اختار اسكتش من الشجرة'))
        p=s.Placement.Base
        vals=z.form('Section origin/أصل المقطع',[(k,v,-1e6) for k,v in zip('XYZ',(p.x,p.y,p.z))])
        if vals:
            F.move(s,V(*vals))
            select(z,s)
        return
    if n=='Edit points':
        obj=z.item()
        if not F.ours(obj) or obj.Operation not in F.CURVES:raise ValueError(z.t('Select a curve in the tree/اختار منحنى من الشجرة'))
    mode=obj.Operation if obj else ('Surface '+n.lower() if z.tab==6 and n in ('Loft','Sweep') else n)
    dlg=FormDialog(z,mode,obj)
    if dlg.exec_():select(z,dlg.resultObject)
def properties(z,o):
    from studio import text
    f=z.fields
    f.addWidget(text(title(z,o.Operation),'#ffcb81'))
    f.addWidget(z.button('Edit/تعديل',lambda:command(z,o.Operation,o),True))
    def toggle():
        o.Visibility=not o.Visibility
        z.sync()
    f.addWidget(z.button('Hide/إخفاء' if o.Visibility else 'Show/إظهار',toggle))
    if 'Invalid' in o.State:
        f.addWidget(text('Invalid • غير صالح','#ff8060'))
    else:
        sh=o.Shape
        if sh.Solids:f.addWidget(text('%.2f mm³'%sh.Volume))
        if sh.Faces:f.addWidget(text('%.2f mm²'%sh.Area))
        if not sh.Faces:f.addWidget(text('%.2f mm'%sh.Length))
    for s in o.Sources:
        f.addWidget(z.button(s.Name,lambda s=s:select(z,s)))
    f.addStretch()
