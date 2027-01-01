"""Classic command manager. Optional, owner-provided icon references stay local."""
from pathlib import Path
from functools import lru_cache
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
import workspace_ui as UI
Q=C.Qt
STYLE="""
QWidget{background:#f7f7f7;color:#121923;font:12px 'Segoe UI'}
QLabel{background:transparent}
QFrame#top,QFrame#ribbon,QFrame#bar{border:0;border-bottom:1px solid #bcbfc2}
QPushButton{background:#efefef;border:1px solid #abadb0;padding:4px 6px}
QPushButton#tab{background:#d5d5d5;border:0;border-right:1px solid #8b8b8b;padding:1px 7px;font-size:11px}
QPushButton#tab:checked{background:#fafafa;font-weight:bold}
QPushButton#quick,QToolButton{background:transparent;border:1px solid transparent;padding:1px;font:11px 'Segoe UI'}
QToolButton:checked,QPushButton:checked{background:#c4c8cb;border:1px solid #676c71}
QPushButton:hover,QPushButton#tab:hover,QToolButton:hover,QMenu::item:selected{background:#d7eaff;border-color:#75a4cd}
QToolButton#managerTab{background:#e6e7e9;border:1px solid #b6b9bd;border-bottom:0}
QToolButton#managerTab:checked{background:#fff;border-top:3px solid #1986c3}
QToolButton#managerTab:hover{background:#d8ebff}
QPushButton:pressed,QToolButton:pressed{background:#accbea}
QPushButton#action{background:#e0f0ff;border:1px solid #4888c0;font-weight:600}
QLineEdit,QComboBox,QDoubleSpinBox,QSpinBox,QPlainTextEdit,QTableWidget{background:white;border:1px solid #b2b7bf;padding:3px;selection-background-color:#3075b2;selection-color:white}
QTreeWidget{outline:0;border:none;font-size:12px}
QTreeWidget::item{height:22px}
QTreeWidget::item:selected{color:#061d33;background:#b6ddfb;border:1px solid #4199d6}
QTreeWidget::item:hover{background:#dceeff}
QSplitter::handle{background:#969ba0}
QStatusBar{border-top:1px solid #999;font-size:11px}
QStatusBar::item{border:0}
QScrollArea{border:none}
QLabel#heading,QLabel#toolName{font-weight:600;padding:5px;border-bottom:1px solid #bbb}
QFrame#group{border:0;border-right:1px solid #c7c7c7}
QToolButton[planned="true"]{color:#747b85}
QMenu{border:1px solid #aaa;padding:3px}
QMenu::item{padding:4px 16px}
QToolTip{background:#fffde8;color:#222;border:1px solid #888;padding:5px}
QToolButton:disabled,QPushButton:disabled{color:#94999d}
"""
# Stable numeric ids also used by existing tools when they request a workspace.
TABS=['Features/عمليات','Sketch/اسكتش','Curves/منحنيات','Surfaces/أسطح','Zayed Laser/زايد ليزر',
      'Export/تصدير','Assembly/تجميع','Direct Editing/تعديل مباشر','Sheet Metal/صاج',
      'Structure System/هياكل','Weldments/لحام','Mold Tools/قوالب','Mesh Modeling/شبكات',
      'Markup/تعليقات','Evaluate/فحص','Add-Ins/إضافات','MBD','Examples/أمثلة']
ORDER=[0,1,3,8,9,10,11,12,7,13,14,15,16,4,6,2,5,17]
# Each tuple is a column. A dash is a divider. Empty keys indicate planned tools.
BARS={
0:[
 ('Extrude:Extruded Boss/Base:36',),('Revolve:Revolved Boss/Base:97',),
 ('Sweep:Swept Boss/Base:138','Loft:Lofted Boss/Base:138',':Boundary Boss/Base:138'),'-',
 ('Cut:Extruded Cut:297',),(':Hole Wizard:349',),(':Revolved Cut:398',),
 (':Swept Cut:439',':Lofted Cut:439',':Boundary Cut:439'),'-',
 ('Fillet:Fillet:555',),('Linear pattern:Linear Pattern:596',),
 (':Rib:632','Draft:Draft:632','Shell:Shell:632'),(':Wrap:697','Intersect:Intersect:697','Mirror:Mirror:697'),'-',
 ('Reference plane:Reference Geometry:800',),('Curves:Curves:852',),(':Instant3D:906',),(':OPJ EXPORT:964',),(':Indent:1012',),'-'],
1:[
 ('Sketch:Sketch:27',),('Smart Dimension:Smart Dimension:82',),'-',
 ('Line::130','Rectangle::130',':Slot:130'),('Circle::171','Arc::171',':Polygon:171'),
 ('Spline::211',':Ellipse:211',':Sketch Fillet:211'),(':Parallelogram:251',':Text:251',':Point:251'),'-',
 ('Trim:Trim Entities:290',),('Convert entities:Convert Entities:340',),('Offset:Offset Entities:389',),(':Offset On Surface:436',),
 ('Mirror:Mirror Entities:472','Linear Pattern:Linear Sketch Pattern:472',':Move Entities:472'),'-',
 ('Relations:Display/Delete Relations:680',),(':Repair Sketch:743',),('Snap:Quick Snaps:788',),'-',
 (':Rapid Sketch:835',),(':Instant2D:887',),(':Shaded Sketch Contours:946',),
 ('Reference plane:Reference Geometry:1005',),(':Dissolve Entities:1060',),(':Take Snapshot:1117',),
 ('Picture:Sketch Picture:1167',),('Normal:Normal To:1215',),(':Split Entities:1263',),'-'],
8:[('New sheet:Base Flange/Tab:39',),(':Convert to Sheet Metal:100',),(':Lofted-Bend:161',),'-',
   (':Edge Flange:215',':Miter Flange:215',':Hem:215'),(':Jog:318',':Sketched Bend:318',':Cross-Break:318'),
   (':Swept Flange:441',),'-',(':Corners:493',),'-',
   (':Forming Tool:532',':Sheet Metal Gusset:532','Smart Joinery:Tab and Slot:532'),(':Stamp:685',),'-',
   ('Cut:Extruded Cut:715',':Simple Hole:715',':Vent:715'),(':Normal Cut:823',),'-',
   ('Unfold:Unfold:919','Fold:Fold:919','Flatten:Flatten:919'),(':No Bends:999',),'-',
   (':Rip:1040',),(':Insert Bends:1072',)],
9:[(':Structure System:39',),(':Primary Member:99',),(':Secondary Member:162',),'-',
   (':Define Connection Element:215',),(':Insert Connection Element:279',),(':Pattern Connection Element:347',),'-',(':Pierce Point:414',)],
7:[(':Move Face:25',),('Move • Rotate:Move/Copy Bodies:85',),'-',('Fillet:Fillet:132',),
   ('Chamfer:Chamfer:175',),'-',('Linear pattern:Linear Pattern:229',),'-',(':Delete/Keep Body:292',),
   (':Delete Face:349',),'-',(':Split:393',),('Union:Combine:435',),'-']}
EXTRA={10:'Weldments|Structural Member|Trim/Extend|Gusset|End Cap|Weld Bead',
       11:'Parting Lines|Shut-off Surfaces|Parting Surfaces|Tooling Split',
       12:'Mesh Body|Segment Mesh|Decimate Mesh',13:'Markup|Ink|Note',
       14:'Measure|Mass Properties|Section Properties|Check|Geometry Analysis',
       15:'Add-Ins',16:'DimXpert|Capture 3D View|Publish 3D PDF'}
PAGES={0:0,1:1,8:2,9:3,7:4}
@lru_cache(maxsize=5)
def reference(page):
    path=Path(__file__).resolve().parents[1]/'ClassicLocal'/f'{page}.png'
    return G.QPixmap(str(path)) if path.exists() else G.QPixmap()

def icon(key,xy=None,page=0,missing=False):
    pix=G.QPixmap(24,24);pix.fill(Q.transparent)
    p=G.QPainter(pix)
    ref=reference(page)
    if xy and ref.width()==1366 and ref.height()==768:
        x,y=xy
        p.drawPixmap(2,2,ref.copy(x-10,y-10,20,20))
    else:
        p.drawPixmap(2,2,UI.icon(key,'#84919a' if missing else '#18567c').pixmap(20,20))
    if missing:
        p.setRenderHint(G.QPainter.Antialiasing)
        p.setPen(G.QColor('white'));p.setBrush(G.QColor('#e02424'));p.drawEllipse(16,0,8,8)
    p.end()
    return G.QIcon(pix)

def planned(w,name):
    return name+' — '+w.t('Not implemented yet/لم يكتمل بعد')

def placeholder(w,name):
    b=W.QToolButton()
    b.setProperty('planned',True)
    b.setToolTip(planned(w,name));b.setAccessibleName(b.toolTip())
    b.clicked.connect(lambda checked=False:w.statusBar().showMessage(b.toolTip(),4000))
    return b

def wrap(s):
    if len(s)<=9:return s
    words=s.split()
    if len(words)==1:return s
    if len(words)==3 and len(s)>19:return '\n'.join(words)
    pos=min(range(1,len(words)),key=lambda i:abs(len(' '.join(words[:i]))-len(s)/2))
    return ' '.join(words[:pos])+'\n'+' '.join(words[pos:])

def arrange(w):
    while w.extra.count():
        old=w.extra.takeAt(0).widget()
        old.hide();old.setParent(None);old.deleteLater()
    todo=dict(w.buttons)
    bar=BARS.get(w.tab,[])
    small=False
    def divider():
        line=W.QFrame();line.setFixedSize(1,76);line.setStyleSheet('background:#c4c4c4')
        w.actions.addWidget(line)
    for col in bar:
        if col=='-':
            divider();continue
        frame=W.QWidget()
        stack=W.QVBoxLayout(frame);stack.setSpacing(0);stack.setContentsMargins(0,0,0,0)
        for i,entry in enumerate(col):
            key,label,x=entry.split(':')
            if key and key not in todo:continue
            b=todo.pop(key) if key else placeholder(w,label)
            if not key:w.buttons[label]=b
            title=b.accessibleName() if w.ar and key else label
            small=len(col)>1
            if not key and small and w.tab==1 and int(x)<264:title=''
            if key and small and not label:title=''
            b.setToolButtonStyle(Q.ToolButtonTextBesideIcon if small else Q.ToolButtonTextUnderIcon)
            partial=(w.tab,key) in ((8,'New sheet'),(8,'Cut'),(7,'Union'))
            b.setIcon(icon(key or label,(int(x),116+i*25),PAGES[w.tab],not key or partial))
            if partial:
                b.setToolTip(b.toolTip()+w.t(' · Partial support/ · متاح جزئيًا'))
            b.setIconSize(C.QSize(22,22))
            b.setText(title if small else wrap(title))
            b.ensurePolished()
            width=max(b.fontMetrics().horizontalAdvance(line) for line in b.text().split('\n'))
            if small:
                b.setFixedHeight(25)
                b.setFixedWidth(38 if not title else width+35)
            else:
                b.setFixedHeight(75)
                b.setFixedWidth(max(40,width+10))
            if key:
                b.setToolTip(label+' — '+b.toolTip() if label and label!=b.toolTip() else b.toolTip())
            stack.addWidget(b)
        stack.addStretch()
        w.actions.addWidget(frame)
    if w.tab==1:
        w.planes.setMinimumWidth(78);w.extra.addWidget(w.planes)
    for label in EXTRA.get(w.tab,'').split('|'):
        if not label:continue
        b=placeholder(w,label);b.setIcon(icon(label,missing=True))
        b.setToolButtonStyle(Q.ToolButtonTextUnderIcon);b.setText(wrap(label))
        w.actions.addWidget(b);w.buttons[label]=b
    if not bar and w.tab<len(UI.GROUPS):
        for title,keys in UI.GROUPS[w.tab]:
            group=[todo.pop(k) for k in keys.split('|') if k in todo]
            if not group:continue
            for b in group:w.actions.addWidget(b)
            divider()
    for b in todo.values():
        if bar:
            b.setToolButtonStyle(Q.ToolButtonTextBesideIcon)
            b.setIconSize(C.QSize(16,16));b.setFixedHeight(25)
            w.extra.addWidget(b)
        else:w.actions.addWidget(b)
    w.actions.addStretch()
    w.actions.invalidate()
    w.strip.widget().setMinimumWidth(w.actions.sizeHint().width())
    w.strip.horizontalScrollBar().setValue(0)
def run_key(w,index,key):
    w.ribbon(index)
    b=w.buttons.get(key)
    if b:
        if w.strip.isAncestorOf(b):w.strip.ensureWidgetVisible(b)
        b.click()
    else:w.statusBar().showMessage(w.t('Finish the current sketch first/أنه الاسكتش الحالي الأول'),4000)

def bar_button(w,layout,label,key,fn=None,xy=None):
    name=w.t(label)
    b=W.QToolButton() if fn else placeholder(w,name)
    if fn:
        b.setToolTip(name);b.setAccessibleName(name)
        b.clicked.connect(lambda checked=False:w.run(fn))
    b.setIcon(icon(key,xy,missing=not fn))
    b.setIconSize(C.QSize(22,22));b.setFixedSize(26,25)
    layout.addWidget(b)
    return b

def search(w):
    lookup={}
    for index,groups in enumerate(UI.GROUPS):
        for _,items in groups:
            for name in items.split('|'):
                if name:lookup.setdefault(name,(index,name))
    for index,bar in BARS.items():
        for col in bar:
            if col=='-':continue
            for item in col:
                key,label,_=item.split(':')
                lookup[label or key]=(index,key or label)
    lookup.pop('Assemble',None)
    for key in ('Surface loft','Surface sweep','Ruled surface','Planar face','Guided patch','Thicken'):
        lookup[key]=(3,key)
    for key in ('Spline 3D','Polyline 3D','Bezier 3D'):
        lookup[key]=(2,key.split(' ')[0] if key.startswith('Bezier') else key)
    lookup.update({'Sketch Picture':(1,'Picture'),'Tab and Slot':(8,'Smart Joinery'),
                   'Extruded Cut':(0,'Cut'),'Extruded Boss/Base':(0,'Extrude')})
    field=W.QLineEdit();w.commandSearch=field
    field.setPlaceholderText(w.t('Search Commands/بحث الأوامر'))
    field.setFixedSize(196,23)
    field.addAction(icon('Search'),W.QLineEdit.LeadingPosition)
    complete=W.QCompleter(sorted(lookup),field)
    complete.setCaseSensitivity(Q.CaseInsensitive);complete.setFilterMode(Q.MatchContains)
    field.setCompleter(complete)
    def submit(s):
        if not s: return
        target=next((k for k in lookup if k.casefold()==s.casefold()),None)
        if not target:target=next((k for k in lookup if s.casefold() in k.casefold()),None)
        if not target:return
        field.clear()
        C.QTimer.singleShot(0,lambda:w.run(lambda:run_key(w,*lookup[target])))
    complete.activated[str].connect(submit)
    field.returnPressed.connect(lambda:submit(field.text().strip()))
    w.head.addWidget(field)

def shell(w,example):
    w.search.setPlaceholderText(w.t('Filter tree/تصفية الشجرة'))
    logo=W.QLabel('ZAYED STUDIO')
    logo.setStyleSheet('font:italic bold 14px Arial;color:#d32619;padding:0 9px')
    logo.setToolTip('Zayed Studio 0.50')
    w.head.addWidget(logo)
    menu=W.QMenuBar();menu.setNativeMenuBar(False);menu.setFixedWidth(264)
    for label,items in [
        ('File/ملف',[('New/جديد',w.new),('Open/فتح',w.open),('Save/حفظ',w.save),('Save As/حفظ باسم',lambda:w.save(True)),('Export/تصدير',lambda:w.ribbon(5))]),
        ('Edit/تحرير',[('Undo/تراجع',lambda:w.history(False)),('Redo/إعادة',lambda:w.history(True)),('Delete/مسح',w.deleteFeature)]),
        ('View/عرض',[('Fit/احتواء',lambda:w.v.view('fit')),('Panels/لوحات',w.panels),('Grid/شبكة',w.v.gridToggle)]),
        ('Insert/إدراج',[(TABS[i],lambda i=i:w.ribbon(i)) for i in ORDER]),
        ('Tools/أدوات',[('Smart Dimension/أبعاد',lambda:run_key(w,1,'Smart Dimension')),('Tab and Slot',lambda:run_key(w,8,'Smart Joinery')),('Prepare for laser/تجهيز الليزر',lambda:run_key(w,5,'Prepare for laser'))]),
        ('Window/نافذة',[('Panels/لوحات',w.panels),('AR · EN',w.language),('Loft example/مثال',example)])]:
        m=menu.addMenu(w.t(label))
        for title,fn in items:m.addAction(w.t(title),lambda checked=False,fn=fn:w.run(fn))
    w.head.addWidget(menu)
    for label,fn,x in [('Home/الرئيسية',lambda:w.ribbon(0),451),('New/جديد',w.new,481),('Open/فتح',w.open,525),
                       ('Save/حفظ',w.save,569),('Print/طباعة',None,613),('Undo/تراجع',lambda:w.history(False),657),
                       ('Redo/إعادة',lambda:w.history(True),703),('Select/تحديد',w.v.cancel,744)]:
        bar_button(w,w.head,label,label.split('/')[0],fn,(x,18))
    w.fileTitle=W.QLabel();w.fileTitle.setAlignment(Q.AlignCenter)
    w.fileTitle.setMinimumWidth(48);w.head.addWidget(w.fileTitle,1)
    if w.d:w.caption()
    search(w)
    w.button(w.head,'AR · EN/EN · AR',w.language,'quick')
    w.choices=[None]*len(TABS)
    for i in ORDER:
        b=w.button(w.tabs,TABS[i],lambda i=i:w.ribbon(i),'tab')
        b.setCheckable(True);b.setFixedHeight(22);w.choices[i]=b
    w.tabs.addStretch()
    for label,k,x in [('Fit/احتواء','fit',630),('Top/علوي','top',710),('Front/أمامي','front',762),('Right/جانبي','right',800),('ISO','iso',882)]:
        bar_button(w,w.views,label,k.title(),lambda k=k:w.v.view(k),(x,220))
    for label,fn in [('Grid/شبكة',w.v.gridToggle),('Dimensions/الأبعاد',w.dimToggle),('Panels/لوحات',w.panels)]:
        bar_button(w,w.views,label,label.split('/')[0],fn)
    for label,fn,x in [('FeatureManager/شجرة التصميم',lambda:w.managerPage(False),54),('PropertyManager/مدير الخصائص',lambda:w.managerPage(True),94),
                       ('Configuration/تكوين',None,134),('Evaluate/فحص',lambda:w.ribbon(14),174),('Appearance/مظهر',None,214)]:
        b=bar_button(w,w.manager,label,label.split('/')[0],fn,(x,242))
        b.setFixedWidth(42)
        if x==174:w.evaluateTab=b
        if x in (54,94):
            b.setCheckable(True)
            b.setObjectName('managerTab')
            if x==54:w.featureTab=b
            else:w.propertyTab=b
    w.managerPage(w.pages.currentWidget()!=w.outline)
    w.manager.addStretch()
    for label,y,fn in [('Front/أمامي',232,lambda:w.v.view('front')),('Right/جانبي',257,lambda:w.v.view('right')),
                       ('Top/علوي',282,lambda:w.v.view('top')),('Left/يسار',307,lambda:w.v.view('left')),
                       ('Back/خلفي',332,lambda:w.v.view('back')),('Bottom/سفلي',357,lambda:w.v.view('bottom')),
                       ('ISO',382,lambda:w.v.view('iso')),('View settings/إعدادات المنظر',421,None),
                       ('Save view/حفظ المنظر',447,None),('Display states/حالات العرض',472,None),
                       ('Previous view/المنظر السابق',496,None),('Next view/المنظر التالي',521,None)]:
        bar_button(w,w.leftRail,label,'ISO',fn,(16,y))
    w.leftRail.addStretch()
    for label,fn,x in [('Rebuild/تحديث',w.refresh,79),('Save As/حفظ باسم',lambda:w.save(True),162),
                       ('Run macro/تشغيل ماكرو',None,26),('Record macro/تسجيل ماكرو',None,81),('Edit macro/تحرير ماكرو',None,134)]:
        line=w.utility if x in (79,162) else w.macros
        bar_button(w,line,label,'Save' if x==162 else 'Modify',fn,(x,51 if line==w.utility else 84))
    w.utility.addStretch();w.macros.addStretch()
    box=W.QWidget()
    box.setSizePolicy(W.QSizePolicy.Preferred,W.QSizePolicy.Preferred)
    w.extra=W.QHBoxLayout(box);w.extra.setContentsMargins(0,0,0,0);w.extra.setSpacing(1)
    w.macros.insertWidget(w.macros.count()-1,box)
    w.utility.addWidget(W.QLabel(w.t('●  Incomplete/●  غير مكتمل')))
    w.utility.itemAt(w.utility.count()-1).widget().setStyleSheet('color:#b32727;padding:4px')
    w.foot.addSpacing(56)
    for title,index in [('Model/المجسم',0),('🔴 3D Views/مناظير 🔴',2),('🔴 Motion Study 1/دراسة الحركة 🔴',6)]:
        if index:
            b=w.button(w.foot,title,lambda title=title:w.statusBar().showMessage(planned(w,w.t(title)),4000),'tab')
            b.setToolTip(planned(w,w.t(title)))
        else:w.button(w.foot,title,lambda:w.ribbon(0),'tab')
    w.foot.addStretch()
    w.units.setText(w.t('Editing Part                 MMGS/تحرير الجزء                 مم')+'     ')

def references(w):
    root=W.QTreeWidgetItem(w.tree,[w.d.Label+' (Default)'])
    root.setIcon(0,icon('Body',(45,292)))
    w.references={}
    for label,key,y in [('Equations/معادلات','eq',315),('Material <not specified>/الخامة غير محددة','mat',337),
                        ('Front Plane/المستوى الأمامي','XZ',359),('Top Plane/المستوى العلوي','XY',381),
                        ('Right Plane/المستوى الجانبي','YZ',403),('Origin/نقطة الأصل','origin',424)]:
        node=W.QTreeWidgetItem(root,[w.t(label)])
        node.setData(0,Q.UserRole+1,key)
        node.setIcon(0,icon('Plane',(68,y),missing=key in ('eq','mat')))
        if key in ('eq','mat'):node.setToolTip(0,planned(w,node.text(0)))
        w.references[key]=node
    root.setExpanded(True)
    return root

def select(w,n):
    if getattr(w,'edgeEditor',None):
        w.statusBar().showMessage(w.t('Preview active · return to PropertyManager to continue/المعاينة مستمرة · ارجع لمدير الخصائص للمتابعة'),3500)
        return
    name=n.data(0,Q.UserRole)
    if name:return w.pick(name)
    key=n.data(0,Q.UserRole+1)
    if key in ('XY','XZ','YZ'):
        if w.editing() or w.pencil.active:
            w.statusBar().showMessage(w.t('Finish sketch first/أنه الاسكتش الأول'),3500)
            return
        w.pick('')
        w.setPlane(['','XY','XZ','YZ'].index(key))
        w.ribbon(1)
        w.v.view({'XY':'top','XZ':'front','YZ':'right'}[key])
        w.tree.setCurrentItem(n)
        w.statusBar().showMessage(n.text(0)+' · '+w.t('Choose a sketch tool/اختار أداة رسم'))
    elif key=='origin':w.v.view('fit')
    elif key:w.statusBar().showMessage(n.toolTip(0),4000)
    else:w.pick('')
