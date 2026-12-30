import FreeCAD as App
if App.GuiUp:
    from PySide import QtCore as C,QtWidgets as W,QtGui as G
    import FreeCADGui as Gui
else:
    from PySide6 import QtCore as C,QtWidgets as W,QtGui as G
import math,csv
import zayed_sheet as S
from Core.workshop import estimate,dimensions

labels=['Flat length/طول الفرد','Width/العرض','Thickness/السُمك','Bend center/مركز الثني','Inside radius/نصف القطر','Angle °/الزاوية °','K-factor/معامل K','Kerf/عرض القطع']
def current(z):
    o=S.sheet(App.ActiveDocument)
    if not o:raise ValueError(z.t('Create a single bend first/ابدأ بصاج بثنية أولًا'))
    return o
def show(z):
    o=current(z)
    if o.ViewObject.Proxy is None:o.ViewObject.Proxy=0
    o.ViewObject.ShapeColor=(.36,.68,.79)
    o.Visibility=True
    z.ribbon(11);z.sync();z.iso()
def new(z):
    z.outside()
    S.create()
    show(z)
def inputs(z):
    return tuple(w.value() for w in z.sheetInputs)
def update(z,mode=None):
    o=current(z)
    vals=list(inputs(z))
    if mode=='Reverse':vals[5]=-vals[5]
    flat=True if mode in ['Unfold','Flat pattern'] else False if mode in ['Fold','Reverse'] else o.Flat
    S.change(o,vals,flat)
    z.sync()
    if flat:Gui.activeDocument().activeView().viewTop()
    else:Gui.activeDocument().activeView().viewAxonometric()
    z.fit()
def export(z):
    o=current(z)
    if any(abs(x-y)>.00005 for x,y in zip(inputs(z),S.values(o))):
        raise ValueError(z.t('Apply changes first/طبّق التعديلات الأول'))
    fn=W.QFileDialog.getSaveFileName(z.win,'DXF','Sheet-Cut.dxf','DXF (*.dxf)')[0]
    if fn:
        if not fn.lower().endswith('.dxf'):fn+='.dxf'
        S.export(o,fn)
        z.win.statusBar().showMessage(fn,8000)
def preview(z):
    p=inputs(z)
    im=G.QPixmap(174,88)
    im.fill(G.QColor('#122330'))
    try:
        a,b,ba=dimensions(*p)
    except ValueError as ex:
        z.info.setText(str(ex));z.section.setPixmap(im);z.sheetApply.setEnabled(False)
        return
    z.sheetApply.setEnabled(True)
    z.info.setText(z.t('Bend length/طول الثني')+'  %.2f mm\nA %.2f   •   B %.2f'%(ba,a,b))
    r=p[4]+p[2]/2
    u=math.radians(abs(p[5]))
    sign=1 if p[5]>0 else -1
    pts=[(0.,0.)]+[(a+r*math.sin(u*i/24),sign*r*(1-math.cos(u*i/24))) for i in range(25)]
    pts.append((pts[-1][0]+b*math.cos(u),pts[-1][1]+sign*b*math.sin(u)))
    x,y=zip(*pts)
    scale=min(154/(max(x)-min(x)),68/max(.001,max(y)-min(y)))
    lines=[C.QPointF(87+(i-(max(x)+min(x))/2)*scale,44-(j-(max(y)+min(y))/2)*scale) for i,j in pts]
    g=G.QPainter(im)
    try:
        g.setRenderHint(G.QPainter.Antialiasing)
        for i,(a,b) in enumerate(zip(lines,lines[1:])):
            g.setPen(G.QPen(G.QColor('#67dcc7' if i in [0,len(lines)-2] else '#ffbb66'),3))
            g.drawLine(a,b)
    finally:g.end()
    z.section.setPixmap(im)
def populate(z,top):
    from studio import clear,text,layout
    o=current(z)
    w=z.fields
    clear(w)
    vals=S.values(o)
    W.QTreeWidgetItem(top,[z.t('Flat sheet/لوح مفرود' if o.Flat else 'Single bend/ثنية واحدة')])
    for label,v in zip(labels,vals):W.QTreeWidgetItem(top,[z.t(label)+'  %g'%v])
    z.tree.expandAll()
    w.addWidget(text(z.t('SHEET • mm/الصاج • مم'),'#6ce7cc'))
    area=W.QScrollArea()
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(C.Qt.ScrollBarAlwaysOff)
    host=W.QWidget()
    host.setObjectName('strip')
    stack=layout(host,True,1,3);area.setWidget(host);w.addWidget(area,1)
    z.sheetInputs=[]
    for i,(label,n) in enumerate(zip(labels,vals)):
        line=z.horizontal(stack)
        line.addWidget(text(z.t(label)))
        f=z.spin(n,-179 if i==5 else 0)
        f.setSuffix('')
        if i==6:f.setMaximum(1)
        if i==5:f.setMaximum(179)
        if i in (6,7):f.setSingleStep(.01)
        z.sheetInputs.append(f)
        line.addWidget(f,1)
        f.valueChanged.connect(lambda *_:preview(z))
    z.section=W.QLabel()
    z.section.setAlignment(C.Qt.AlignCenter)
    w.addWidget(z.section)
    z.info=text('');z.info.setWordWrap(True);w.addWidget(z.info)
    z.sheetApply=z.button('Apply/تطبيق',lambda:update(z),True)
    w.addWidget(z.sheetApply)
    row=z.horizontal(w)
    row.addWidget(z.button('Fold/طي' if o.Flat else 'Unfold/فرد',lambda:update(z,'Fold' if o.Flat else 'Unfold')))
    row.addWidget(z.button('DXF',lambda:export(z)))
    preview(z)

COST=('Area','Price','SheetX','SheetY','Minutes','MachineRate','LaborRate','Waste','Extra','Margin','Quantity')
WORDS=['Net area (cm²)/صافي المساحة سم²','Sheet price/ثمن اللوح','Sheet length mm/طول اللوح مم','Sheet width mm/عرض اللوح مم','Minutes per unit/دقائق للقطعة','Machine per hour/الماكينة للساعة','Labor per hour/العامل للساعة','Extra material %/هالك إضافي %','Overhead per unit/مصروفات للقطعة','Sales margin %/هامش البيع %','Quantity/الكمية']
class Pricing(W.QDialog):
    def __init__(self,z,focus='Quote'):
        super().__init__(z.win)
        self.z=z
        self.d=z.doc()
        self.setWindowTitle(z.t('Cost • EGP estimate/تقدير التكلفة بالجنيه'))
        self.setLayoutDirection(C.Qt.RightToLeft if z.ar else C.Qt.LeftToRight)
        self.setMinimumWidth(500)
        self.edits=[]
        area,self.parts=S.material_area(self.d)
        self.auto=area is not None
        old=self.d.getObject('ZayedEstimate')
        if not App.GuiUp:
            from workspace_ui import tool_layout
            lay=tool_layout(self,'Cost')
        else:lay=W.QVBoxLayout(self)
        title=W.QLabel(z.t('Net area from applied geometry/المساحة من الموديل المعتمد' if self.auto else 'Enter net area manually/أدخل المساحة يدويًا'))
        lay.addWidget(title)
        form=W.QFormLayout()
        lay.addLayout(form)
        for i,(key,default) in enumerate(zip(COST,[0,0,2440,1220,0,0,0,0,0,0,1])):
            field=W.QDoubleSpinBox()
            field.setLocale(C.QLocale.c())
            field.setDecimals(0 if i==10 else 4)
            field.setRange(1 if i in (2,3,10) else 0,99.99 if i==9 else 1e9)
            field.setValue(area/100 if i==0 and self.auto else getattr(old,key,default))
            if i==0 and self.auto:field.setReadOnly(True)
            form.addRow(z.t(WORDS[i]),field)
            field.valueChanged.connect(self.refresh)
            self.edits.append(field)
        self.summary=W.QLabel()
        self.summary.setStyleSheet('background:#122c38;color:#79ecd3;padding:10px;font-size:14px')
        self.summary.setWordWrap(True)
        lay.addWidget(self.summary)
        acts=W.QHBoxLayout();lay.addLayout(acts)
        self.savebtn=W.QPushButton(z.t('Save inputs/حفظ القيم'))
        self.savebtn.setObjectName('action')
        self.csvbtn=W.QPushButton(z.t('Export CSV/تصدير CSV'))
        self.savebtn.clicked.connect(lambda:z.run(self.persist))
        self.csvbtn.clicked.connect(lambda:z.run(self.csv))
        acts.addWidget(self.savebtn);acts.addWidget(self.csvbtn)
        self.refresh()
        self.edits[{'Sheet cost':1,'Time':4,'Waste':7,'Labor':6,'Overhead':8,'Margin':9,'Quote':10}.get(focus,1)].setFocus()
    def refresh(self,*_):
        self.args=[f.value() for f in self.edits]
        a,price,x,y,*rest=self.args
        self.savebtn.setEnabled(False);self.csvbtn.setEnabled(False)
        if min(a,price)<=0:
            self.summary.setText(self.z.t('Enter sheet price and area/أدخل ثمن اللوح والمساحة'))
            return
        if any(not ((u<=x and v<=y) or (v<=x and u<=y)) for u,v in self.parts):
            self.summary.setText(self.z.t('Part exceeds stock size/مقاس القطعة أكبر من اللوح'))
            return
        self.result=estimate(a*100,price,x,y,*rest)
        self.summary.setText(self.z.t('Material %.2f  •  Run %.2f\nUnit cost %.2f  •  Sale %.2f\nTotal %.2f EGP/خامة %.2f  •  تشغيل %.2f\nتكلفة الوحدة %.2f  •  البيع %.2f\nالإجمالي %.2f جنيه')%self.result)
        self.savebtn.setEnabled(True);self.csvbtn.setEnabled(True)
    def persist(self):
        import model
        with model.transaction(self.d,'Estimate'):
            obj=self.d.getObject('ZayedEstimate') or self.d.addObject('App::VarSet','ZayedEstimate')
            for k,n in zip(COST,self.args):
                if k=='Area' and self.auto:continue
                if k not in obj.PropertiesList:obj.addProperty('App::PropertyFloat',k,'Estimate')
                setattr(obj,k,n)
        self.accept()
    def csv(self):
        fn=W.QFileDialog.getSaveFileName(self,'CSV','Quote.csv','CSV (*.csv)')[0]
        if fn:
            if not fn.lower().endswith('.csv'):fn+='.csv'
            with open(fn,'w',encoding='utf-8-sig',newline='') as file:
                write=csv.writer(file).writerow
                write(['Estimate','EGP'])
                for k,v in zip(WORDS,self.args):write([self.z.t(k),v])
                for k,v in zip(('Material','Run','Unit cost','Unit sale','Total'),self.result):write([k,round(v,2)])
