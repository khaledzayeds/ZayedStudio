"""Zayed Studio desktop ribbon. All artwork comes from the built-in vector set."""
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
import workspace_ui as UI
from studio_catalog import SPACES,MORE,RESERVED,LINKS,PRIORITY
Q=C.Qt
STYLE=UI.STYLE+"""
QWidget{background:#101923;color:#e1ebf3;font:12px 'Segoe UI'}
QFrame#top,QFrame#ribbon,QFrame#bar,QScrollArea#panel{border:0;border-bottom:1px solid #314354;border-radius:0}
QLabel{background:transparent}
QLabel#toolName{font:600 14px 'Segoe UI';color:#51e6ce;padding:4px}
QMenuBar{background:transparent;spacing:3px}
QMenuBar::item{padding:4px}
QMenuBar::item:selected{background:#284052}
QPushButton#space{border:0;border-bottom:3px solid transparent;background:transparent;border-radius:0;padding:4px 14px;font:600 14px 'Segoe UI'}
QPushButton#space:checked{border-bottom:3px solid #39d9bc;background:#163138;color:#60f5d8}
QPushButton#space:hover,QToolButton:hover,QPushButton#quick:hover{background:#234052}
QPushButton#tab,QPushButton#quick{padding:2px 9px;border-radius:3px}
QPushButton#tab:checked{background:#174741;color:#76f6de;border:1px solid #258878}
QToolButton{padding:2px;font-size:12px}
QToolButton#managerTab{border-radius:0;border:0;border-bottom:2px solid transparent;font-weight:600}
QToolButton#managerTab:checked{border-bottom:2px solid #38dfbc;color:#64f3da;background:#143832}
QToolButton[planned="true"]{color:#a2b4c4}
QTreeWidget::item{height:23px}
QTreeWidget::item:selected{background:#19504d}
QLineEdit,QSpinBox,QDoubleSpinBox,QComboBox{padding:3px}
QScrollBar:horizontal{height:7px;background:#0e1821}
QScrollBar::handle:horizontal{background:#435d71;min-width:30px;border-radius:3px}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0}
QSplitter::handle{background:#324252;width:2px}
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
TABS[4]='Wood/الخشب'
TABS.extend(name for name,_ in MORE)
ORDER=[i for _,items in SPACES for i in items]
for i,(_,items) in enumerate(MORE,18):EXTRA[i]=items
for i,items in RESERVED.items():EXTRA[i]=(EXTRA.get(i,'')+'|'+items).strip('|')

def icon(key,xy=None,page=0,missing=False):
    pix=G.QPixmap(28,28);pix.fill(Q.transparent)
    p=G.QPainter(pix)
    p.drawPixmap(1,2,UI.icon(key,'#92a7bb' if missing else '#d4e8f2').pixmap(24,24))
    if missing:
        p.setRenderHint(G.QPainter.Antialiasing)
        p.setPen(G.QColor('#101923'));p.setBrush(G.QColor('#ff5265'));p.drawEllipse(19,0,9,9)
    p.end()
    return G.QIcon(pix)

def navigate(w,index):
    space=next(n for n,(_,ids) in enumerate(SPACES) if index in ids)
    for n,b in enumerate(w.spaces):b.setChecked(n==space)
    for i,b in enumerate(w.choices):
        b.setVisible(i in SPACES[space][1])
        b.setChecked(i==index)
    w.tabStrip.widget().layout().activate()
    w.tabStrip.ensureWidgetVisible(w.choices[index])
    for b in w.send:b.setVisible(space==0)

def arrange(w):
    i=w.tab
    for col in BARS.get(i,[]):
        if col=='-':continue
        for entry in col:
            key,label,_=entry.split(':')
            if not key and label not in w.buttons:w.buttons[label]=placeholder(w,label)
    for label in EXTRA.get(i,'').split('|'):
        if label and label not in w.buttons:w.buttons[label]=placeholder(w,label)
    order=PRIORITY.get(i,'').split('|')
    keys=list(dict.fromkeys([k for k in order if k in w.buttons]+list(w.buttons)))
    w.allTools.clear()
    if i==1:
        w.planes.setMinimumWidth(80)
        w.actions.addWidget(w.planes)
    width=8
    if i==1:
        w.planes.setFixedWidth(82)
        width+=83
    for key in keys:
        b=w.buttons[key]
        planned=bool(b.property('planned'))
        partial=(i,key) in ((8,'New sheet'),(8,'Cut'),(7,'Union'))
        if partial:b.setToolTip(b.toolTip()+w.t(' · Partial support/ · متاح جزئيًا'))
        b.setIcon(icon(key,missing=planned or partial))
        b.setIconSize(C.QSize(28,28))
        b.setToolButtonStyle(Q.ToolButtonTextUnderIcon)
        b.setText(wrap(key if planned else b.text()))
        b.setFixedHeight(64)
        b.ensurePolished()
        b.setFixedWidth(max(58,max(b.fontMetrics().horizontalAdvance(x) for x in b.text().splitlines())+18))
        width+=b.width()+1
        w.actions.addWidget(b)
        a=w.allTools.addAction(b.icon(),key if planned else b.accessibleName())
        a.triggered.connect(lambda checked=False,b=b:(w.strip.ensureWidgetVisible(b),b.click()))
    w.actions.addStretch()
    w.strip.widget().setMinimumWidth(width)
    w.actions.invalidate()
    w.strip.horizontalScrollBar().setValue(0)
    w.finishQuick.setVisible(i==1)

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
    b.setIcon(icon({'Undo':'↶','Redo':'↷','Horizontal':'Horizontal relation','FeatureManager':'Body','PropertyManager':'Modify'}.get(key,key),missing=not fn))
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
    for i,names in EXTRA.items():
        for name in names.split('|'):lookup.setdefault(name,(i,name))
    for k in ('Sketch','Finish','Cancel','Bezier','Normal'):lookup[k]=(1,k)
    from sketch_mouse import RELATIONS
    for label in RELATIONS+['Construction','Delete selection','Link holes','Extend','Separation']:
        key=label.split('/')[0]
        lookup[key]=(1,key)
    lookup.pop('Assemble',None)
    for key in ('Surface loft','Surface sweep','Ruled surface','Planar face','Guided patch','Thicken'):
        lookup[key]=(3,key)
    for key in ('Spline 3D','Polyline 3D','Bezier 3D'):
        lookup[key]=(2,key.split(' ')[0] if key.startswith('Bezier') else key)
    lookup.update({'Sketch Picture':(1,'Picture'),'Tab and Slot':(8,'Smart Joinery'),
                   'Extruded Cut':(0,'Cut'),'Extruded Boss/Base':(0,'Extrude')})
    field=W.QLineEdit();w.commandSearch=field
    field.setPlaceholderText(w.t('Search Commands/بحث الأوامر'))
    field.setFixedSize(222,27)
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
    logo=W.QLabel('Z   Zayed Studio')
    logo.setStyleSheet('font:bold 17px Segoe UI;color:#43e1c2;padding:0 9px')
    logo.setToolTip('Zayed Studio 0.54')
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
    w.spaces=[]
    for (label,ids),key in zip(SPACES,['Modify','Smart Joinery','Reference','Panels','Export']):
        b=w.button(w.utility,label,lambda i=ids[0]:w.ribbon(i),'space')
        b.setIcon(UI.icon(key));b.setIconSize(C.QSize(21,21))
        b.setCheckable(True);b.setFixedHeight(34);w.spaces.append(b)
    w.utility.addStretch()
    import send_ui
    w.send=[w.button(w.utility,send_ui.TITLE,lambda:send_ui.open_panel(w))]
    w.send[0].setToolTip(w.t('Link bodies in this document/ربط الأجسام بالتجميع داخل نفس الملف'))
    b=placeholder(w,w.t('Send to Slicing/إرسال للشرائح'))
    b.setText(w.t('Send to Slicing/إرسال للشرائح'));b.setIcon(icon('Reference',missing=True))
    b.setToolButtonStyle(Q.ToolButtonTextBesideIcon)
    w.utility.addWidget(b);w.send.append(b)
    w.choices=[None]*len(TABS)
    for i in ORDER:
        b=w.button(w.tabs,TABS[i],lambda i=i:w.ribbon(i),'tab')
        b.setCheckable(True);b.setFixedHeight(26);w.choices[i]=b
    w.tabs.addStretch()
    for label,k,x in [('Fit/احتواء','fit',630),('Top/علوي','top',710),('Front/أمامي','front',762),('Right/جانبي','right',800),('ISO','iso',882)]:
        bar_button(w,w.views,label,k.title(),lambda k=k:w.v.view(k),(x,220))
    for label,fn in [('Grid/شبكة',w.v.gridToggle),('Dimensions/الأبعاد',w.dimToggle),('Panels/لوحات',w.panels)]:
        bar_button(w,w.views,label,label.split('/')[0],fn)
    for label,fn,x in [('FeatureManager/شجرة التصميم',lambda:w.managerPage(False),54),('PropertyManager/مدير الخصائص',lambda:w.managerPage(True),94),
                       ('Configuration/تكوين',None,134),('Evaluate/فحص',lambda:w.ribbon(14),174),('Appearance/مظهر',None,214)]:
        b=bar_button(w,w.manager,label,label.split('/')[0],fn,(x,242))
        b.setFixedWidth(27)
        if x==174:w.evaluateTab=b
        if x in (54,94):
            b.setFixedWidth(68)
            b.setToolButtonStyle(Q.ToolButtonTextOnly)
            b.setText(w.t('Model/الشجرة' if x==54 else 'Properties/الخصائص'))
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
        bar_button(w,w.leftRail,label,label.split('/')[0],fn,(16,y))
    w.leftRail.addStretch()
    for label,fn,x in [('Rebuild/تحديث',w.refresh,79),('Save As/حفظ باسم',lambda:w.save(True),162),
                       ('Run macro/تشغيل ماكرو',None,26),('Record macro/تسجيل ماكرو',None,81),('Edit macro/تحرير ماكرو',None,134)]:
        bar_button(w,w.foot,label,'Save' if x==162 else 'Modify',fn)
    w.macros.parentWidget().hide()
    w.finishQuick=w.button(w.foot,'✓ Finish sketch/✓ إنهاء الرسم',lambda:w.buttons['Finish'].click(),'tab')
    w.foot.addStretch()
    legend=W.QLabel(w.t('●  In development   /●  قيد التطوير   '))
    legend.setStyleSheet('color:#ff7782')
    w.foot.addWidget(legend)
    for title,index in [('Model/المجسم',0),('🔴 3D Views/مناظير 🔴',2),('🔴 Motion Study 1/دراسة الحركة 🔴',6)]:
        if index:
            b=w.button(w.foot,title,lambda title=title:w.statusBar().showMessage(planned(w,w.t(title)),4000),'tab')
            b.setToolTip(planned(w,w.t(title)))
        else:w.button(w.foot,title,lambda:w.ribbon(0),'tab')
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
    w.picker.closePicker()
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
