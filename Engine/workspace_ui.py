"""Reusable command groups and line icons for the standalone desktop."""
from functools import lru_cache
from PySide6 import QtGui as G,QtCore as C,QtWidgets as W,QtSvg
Q=C.Qt

STYLE="""
QWidget{background:#151c24;color:#d8e1e9;font:13px 'Segoe UI'}
QFrame#bar, QFrame#panel, QScrollArea#panel, QFrame#ribbon{background:#1c242e;border:1px solid #33404e;border-radius:8px}
QFrame#top{background:#191f28;border-bottom:1px solid #303d49}
QLabel{background:transparent}
QLabel#title{color:#aec0cd;font:600 12px 'Segoe UI';padding:4px 1px}
QLabel#heading{color:#f0f5f8;font:600 13px 'Segoe UI';padding:6px 2px 10px;border-bottom:1px solid #33404e}
QLabel#section{color:#98a9b8;font-size:11px}
QFrame#group{background:transparent;border:0;border-right:1px solid #37424f}
QPushButton{border:1px solid #364450;background:#242f3b;border-radius:5px;padding:6px 8px}
QPushButton:hover,QToolButton:hover{background:#314653;border-color:#4f7780}
QPushButton:pressed,QToolButton:pressed{background:#254d54}
QPushButton:checked,QPushButton#action,QPushButton#tab:checked{background:#38c6b4;color:#092524;border-color:#59d6c5;font-weight:600}
QPushButton#action:hover{background:#65dfcf}
QPushButton#tab{background:transparent;border-color:transparent;border-radius:6px;color:#b9c7d2;padding:6px 10px}
QPushButton#tab:hover,QPushButton#quick:hover{background:#334150;color:white}
QPushButton#quick{background:transparent;border:none;padding:5px}
QToolButton{background:transparent;border:1px solid transparent;color:#c5d4df;font-size:11px;padding:3px;border-radius:5px}
QToolButton:checked{background:#254948;border:1px solid #42b9a9;color:#70efda}
QToolButton:disabled,QPushButton:disabled{color:#657788}
QTreeWidget,QDoubleSpinBox,QLineEdit,QComboBox,QPlainTextEdit,QSpinBox,QTableWidget{background:#141b23;border:1px solid #374652;padding:5px;border-radius:5px;selection-background-color:#275358}
QDoubleSpinBox:focus,QLineEdit:focus,QComboBox:focus{border-color:#43c7b5}
QTreeWidget{border:none;background:transparent;outline:0;padding:0}
QTreeWidget::item{height:30px;padding:1px;border-radius:4px}
QTreeWidget::item:selected{background:#30414b;color:#f1f7f9}
QTreeWidget::item:hover{background:#283642}
QScrollArea{border:none}
QSplitter::handle{background:#141b23}
QStatusBar{color:#aebfce;background:#1b232c;border-top:1px solid #34414e;font-size:11px}
QStatusBar::item{border:none}
QToolTip{background:#253444;color:#f0f6ff;padding:5px;border:1px solid #546678}
QSlider::groove:horizontal{height:3px;background:#36434f}
QSlider::sub-page:horizontal{background:#309c93}
QSlider::handle:horizontal{background:#bed0da;width:11px;margin:-4px 0;border-radius:5px}
QMenu{background:#1e2a36;padding:5px;border:1px solid #415365}
QMenu::item{padding:6px 20px}
QMenu::item:selected{background:#325362}
QDialog{background:#191f28}
QDialog QLabel,QDialog QCheckBox,QDialog QRadioButton{background:transparent}
QDialog QFrame#toolHeading{background:#212e39;border:1px solid #384859;border-radius:6px}
QDialog QLabel#toolName{font:600 14px 'Segoe UI';color:#e2edf4}
QDialog QFrame#card,QDialog QGroupBox{background:#1c2631;border:1px solid #354655;border-radius:7px}
QDialog QGroupBox{margin-top:12px;padding:9px}
QDialog QGroupBox::title{subcontrol-origin:margin;padding:0 5px;color:#66d6c6}
QDialog QHeaderView::section{background:#263542;color:#cee0e9;padding:5px;border:none;border-right:1px solid #354655}
QDialog QTableWidget,QDialog QListWidget{gridline-color:#31404e;background:#131b24;alternate-background-color:#1c2631;selection-background-color:#235058;border:1px solid #354655;border-radius:5px}
QDialog QListWidget::item{padding:5px}
QDialog QCheckBox,QDialog QRadioButton{spacing:7px;padding:2px 0}
QDialog QCheckBox:checked,QDialog QRadioButton:checked{color:#68dfce}
QCheckBox::indicator,QRadioButton::indicator{width:13px;height:13px;border:1px solid #849aaa;border-radius:3px;background:#121c24}
QRadioButton::indicator{border-radius:7px}
QCheckBox::indicator:checked,QRadioButton::indicator:checked{background:#45d5be;border:3px solid #28625f;width:9px;height:9px}
QCheckBox::indicator:indeterminate{background:#72969b}
QCheckBox::indicator:hover,QRadioButton::indicator:hover{border-color:#67ead7}
QCheckBox::indicator:disabled,QRadioButton::indicator:disabled{border-color:#46545e}
QDialog QProgressBar{background:#131b24;border:1px solid #354655;border-radius:4px;text-align:center}
QDialog QProgressBar::chunk{background:#28776f}
QDialog QPushButton#Apply,QDialog QPushButton:default{background:#38c6b4;color:#092524;border-color:#59d6c5;font-weight:600}
QDialog QPushButton:disabled{background:#222d37;color:#72808c;border-color:#34434e}
QDialog QPushButton#action:enabled:hover,QDialog QPushButton#Apply:enabled:hover{background:#65dfcf}
QDialog QScrollArea{background:transparent}
"""

def tool_layout(dialog,key,kind=W.QVBoxLayout,existing=False):
    """Shared chrome for tool windows. Native file dialogs stay OS-managed."""
    owner=dialog.parentWidget()
    dialog.setLayoutDirection(Q.RightToLeft if getattr(owner,'ar',False) else Q.LeftToRight)
    glyph=icon(key,'#58dcca')
    dialog.setWindowIcon(glyph)
    outer=W.QVBoxLayout(dialog)
    outer.setContentsMargins(12,12,12,12)
    outer.setSpacing(8)
    if not existing:
        bar=W.QFrame();bar.setObjectName('toolHeading')
        line=W.QHBoxLayout(bar);line.setContentsMargins(9,7,9,7)
        mark=W.QLabel();mark.setPixmap(glyph.pixmap(20,20))
        line.addWidget(mark)
        name=W.QLabel(dialog.windowTitle())
        name.setTextFormat(Q.PlainText)
        name.setObjectName('toolName')
        name.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        name.setToolTip(dialog.windowTitle())
        line.addWidget(name,1)
        outer.addWidget(bar)
    inner=kind()
    inner.setSpacing(7)
    outer.addLayout(inner,1)
    return inner
PATHS={
'Linked copy':'M2 2H15V8H8V15H2ZM10 10H22V22H10Z',
'Link dimensions':'M2 7H22M2 4V10M22 4V10M6 15H18M6 19H18',
'Insert part':'M2 4H11L14 7H22V20H2ZM12 9V17M8 13H16',
'Smart Joinery':'M2 2H22V9H16V14H9V9H2ZM2 12H6V17H19V12H22V22H2Z',
'Fit slot':'M2 8H8V15H16V8H22V21H2ZM10 1H14V12H10Z',
'Prepare for laser':'M1 3H23V21H1ZM4 6H11V18H4ZM14 6H20V11H14ZM14 14H20V18H14Z',
'Panels from drawing':'M1 5L8 2L15 5L8 8ZM1 5V16L8 20L15 16V5M8 8V20M18 8H23M18 12H23M18 16H23',
'Drive joint':'M2 7H22M2 17H22M11 7A3 3 0 1 1 5 7A3 3 0 1 1 11 7M19 17A3 3 0 1 1 13 17A3 3 0 1 1 19 17',
'Joint preview':'M21 12A9 9 0 1 1 12 3L15 3M11 0L15 3L11 6M9 8L16 12L9 16Z',
'Concentric':'M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12M17 12A5 5 0 1 1 7 12A5 5 0 1 1 17 12M12 0V24',
'AxisMate':'M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12M17 12A5 5 0 1 1 7 12A5 5 0 1 1 17 12M12 0V24',
'Mate':'M2 5H14V10H2Z M10 14H22V19H10Z M6 11V17H8 M18 13V7H16',
'FaceMate':'M2 5H14V10H2Z M10 14H22V19H10Z M6 11V17H8 M18 13V7H16',
'Import':'M4 2H14L20 8V13 M14 2V8H20 M4 2V22H13 M13 17H23 M19 13L23 17L19 21',
'Vector':'M3 19Q13 19 20 4 M1 17H5V21H1Z M18 2H22V6H18Z M3 17L6 5H18 M4 3H8V7H4Z',
'New':'M5 2H14L20 8V22H5Z M14 2V8H20',
'Open':'M2 19V5H10L13 8H21V10 M2 20L6 10H23L19 20Z',
'Save':'M3 3H17L21 7V21H3Z M7 3V10H16V3 M7 21V14H17V21',
'Save as':'M3 3H17L20 6V10 M7 3V9H15V3 M3 3V21H9 M11 21L12 17 20 9 23 12 15 20Z',
'↶':'M9 4L3 10 9 16 M3 10H15A6 6 0 0 1 15 22H10',
'↷':'M15 4L21 10 15 16 M21 10H9A6 6 0 0 0 9 22H14',
'Search':'M16 16L22 22 M18 10A8 8 0 1 1 2 10A8 8 0 1 1 18 10',
'Line':'M5 19L19 5 M2 18H6V22H2Z M18 2H22V6H18Z',
'Arc':'M3 19Q5 4 19 3 M2 18H5V21H2Z M18 2H21V5H18Z',
'Spline':'M2 18C8 -16 14 42 22 5 M2 17H5V20H2Z M19 4H22V7H19Z',
'Bezier':'M2 19C9 19 14 5 22 5 M2 5H22 M2 19H22 M2 3H5V6H2Z M19 18H22V21H19Z',
'Rectangle':'M2 4H22V20H2Z M18 20H24 M21 17V23',
'Circle':'M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12 M10 12H14 M12 10V14',
'Fillet':'M3 22V15A12 12 0 0 1 15 3H22',
'Chamfer':'M3 22V12L12 3H22 M3 22H22V3',
'Trim':'M9 9L22 20 M9 15L22 4 M9 7A3.5 3.5 0 1 1 2 7A3.5 3.5 0 1 1 9 7 M9 17A3.5 3.5 0 1 1 2 17A3.5 3.5 0 1 1 9 17',
'Offset':'M3 3V14Q3 21 10 21H22 M7 3V13Q7 17 11 17H22 M11 3V10Q11 13 15 13H22',
'Mirror':'M12 2V22 M3 20H9V5Z M21 20H15V5Z',
'Linear':'M2 3H8V9H2Z M16 3H22V9H16Z M2 15H8V21H2Z M16 15H22V21H16Z M10 6H14 M5 11V13',
'Circular':'M10 1H14V5H10Z M10 19H14V23H10Z M1 10H5V14H1Z M19 10H23V14H19Z M5 5L7 7 M17 17L19 19 M5 19L7 17 M17 7L19 5',
'Extrude':'M3 8L12 3 21 8 12 13Z M3 8V17L12 22 21 17V8 M12 13V22 M12 1V8 M9 4L12 1 15 4',
'Cut':'M2 7L12 2 22 7 12 12Z M2 7V16L12 22 22 16V7 M12 12V22 M8 7L12 5 16 7 12 9Z',
'ISO':'M3 7L12 2 21 7 12 12Z M3 7V17L12 22 21 17V7 M12 12V22',
'Top':'M3 3H21V21H3Z M3 7H21',
'Front':'M4 6H20V21H4Z M2 3H22',
'Right':'M3 3H20V20H3Z M16 3V20',
'Fit':'M3 9V3H9 M15 3H21V9 M21 15V21H15 M9 21H3V15 M7 7H17V17H7Z',
'Grid':'M8 2V22 M16 2V22 M2 8H22 M2 16H22',
'Dims':'M3 5V19 M21 5V19 M3 12H21 M7 8L3 12 7 16 M17 8L21 12 17 16',
'Panels':'M2 4H22V20H2Z M7 4V20 M17 4V20',
'Finish':'M3 12L9 18 21 5',
'Cancel':'M5 5L19 19 M5 19L19 5',
'Angle':'M22 20H2L17 3 M10 20Q11 16 8 13',
'Parallel':'M3 18L12 3 M12 21L21 6',
'Tangent':'M2 20H22 M20 12A8 8 0 1 1 4 12A8 8 0 1 1 20 12',
'Snap':'M9 3V14A3 3 0 0 0 15 14V3H20V14A8 8 0 0 1 4 14V3Z M4 8H9 M15 8H20',
'Modify':'M4 20L9 15 20 4 M3 21L5 15 16 4 20 8 9 19Z',
'Relations':'M9 6L12 3A6 6 0 0 1 21 12L17 16 M7 8L3 12A6 6 0 0 0 12 21L16 17 M8 16L16 8',
'Artwork':'M12 1L15 8 23 12 15 16 12 23 9 16 1 12 9 8Z M9 12L12 9 15 12 12 15Z',
'Loft':'M2 18Q12 10 22 18Q12 26 2 18L6 5Q12 0 18 5L22 18 M6 5Q12 10 18 5',
'Guided':'M2 18Q6 1 20 4L22 13Q10 11 6 22Z M4 20Q9 7 21 8 M8 7L13 15',
'Picture':'M2 4H22V20H2Z M3 17L9 10L14 15L17 12L22 17 M15 8A2 2 0 1 0 19 8A2 2 0 1 0 15 8',
'Fix':'M5 10H19V22H5Z M8 10V6A4 4 0 0 1 16 6V10M12 14V18',
'Reference':'M2 10L15 4L22 8L9 14Z M2 16L9 20L22 14 M2 10V16 M22 8V14',
'Convert':'M2 4H15V13H2Z M7 17V21H21V11H18 M11 10L17 16 M12 16H17V11',
'StudioPlane':'M2 15L12 4H22L12 15Z M5 19H16L22 12',
'Round':'M4 18Q4 3 18 3L19 9Q10 8 10 18 M4 18C4 14 10 14 10 18C10 22 4 22 4 18',
'Thicken':'M2 13Q9 3 22 8V13Q9 8 2 18Z M8 4V1 M5 3L8 1L11 3 M14 16V23 M11 20L14 23L17 20',
'Sweep':'M2 5Q18 3 20 19 M3 10Q14 9 15 21 M2 5L3 10 M15 21Q20 23 20 19L15 21',
'Revolve':'M12 1V23 M12 4H19V15H12 M6 12C-6 21 23 25 22 15 M5 8L6 13 1 13',
'Shell':'M3 4L12 9 21 4V17L12 22 3 17Z M3 4L12 1 21 4 M12 9V22',
'Draft':'M3 20L7 4H17L21 20Z M3 20V5 M21 20V5',
'Wood':'M2 10L16 3 22 7 8 15Z M2 10V15L8 20 22 12V7 M8 15V20 M8 10L15 6',
'Fold':'M2 5H8V15H22V21H2Z M13 4Q21 4 20 12 M17 9L20 12 23 9',
'Unfold':'M2 16H22V21H2Z M4 13Q12 1 20 13 M16 13H20V9',
'Cost':'M4 2H20V22H4Z M7 6H17 M8 11H10 M14 11H16 M8 16H10 M14 16H16',
'Living':'M3 3V14 M7 9V21 M11 3V14 M15 9V21 M19 3V14',
'Export':'M3 7H10V3L21 11 10 18V14H3 M3 18V22H21V18',
'Move':'M12 2V22 M2 12H22 M9 5L12 2 15 5 M9 19L12 22 15 19 M5 9L2 12 5 15 M19 9L22 12 19 15'}
@lru_cache(maxsize=160)
def icon(key,color='#c5d8e3'):
    name=key.split()[0]
    name={'Smart':'Dims','Gap':'Dims','Dimensions':'Dims','Back':'↶','Body':'ISO','Sketch':'Modify','Hinge':'Living','Surface':'Loft','Polyline':'Line','DXF':'Export','STEP':'Export','STL':'Export','Blender':'Export','Add':'Fold','Plane':'Top','Planar':'Top'}.get(name,name)
    path=PATHS.get(key,PATHS.get(name,PATHS['ISO']))
    pixel=G.QPixmap(64,64);pixel.fill(Q.transparent)
    p=G.QPainter(pixel)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 26 26"><path transform="translate(1 1)" d="{path}" stroke="{color}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
    QtSvg.QSvgRenderer(svg.encode()).render(p)
    p.end()
    return G.QIcon(pixel)

GROUPS=[
 [('Features/عمليات','Extrude|Cut|Wood Base'),('Modify/تعديل','Fillet|Chamfer|Shell|Draft'),('Shape/تشكيل','Loft|Sweep|Revolve|Round sweep'),('Tools/أدوات','Reference plane|Move section|Smart Dimension')],
 [('Reference/مرجع','Reference plane|Picture|Convert entities'),('Sketch/رسم','Line|Arc|Spline|Bezier|Rectangle|Circle'),('Modify/تعديل','Modify|Trim|Mirror|Offset'),('Pattern/تكرار','Linear Pattern|Circular Pattern'),('Constrain/قيود','Smart Dimension|Relations|Snap|Gap|Angle|Parallel|Tangent'),('Import/استيراد','Import Vector|Artwork'),('Session/جلسة','Back|Cancel|Finish|Extrude')],
 [('3D curves/منحنيات مجسمة','')],
 [('Surfaces/أسطح','')],
 [('Panel/لوح','Wood Base|New sheet|New box|Artwork'),('Bending/ثني','Wood Bend|Add bend|Fold|Unfold'),('Hinges/مفصلات','Living Hinges|Fold study|Hinge lab'),('Output/إخراج','Cost|DXF|Prepare for laser')],
 [('Mesh/شبكات','Blender .blend|STL'),('CAD/تصميم','STEP|DXF|Prepare for laser')],
 [('Build/تجميع','Insert part|Move component|Rigid link|Fix or float|Reference plane|Smart Joinery|Panels from drawing|Mate faces|Slot mate|Concentric|Drive joint|Joint preview|New assembly|Dimensions|Add panel'),('View/عرض','Interference|Explode|Assemble|Prepare for laser'),('Export/تصدير','STEP|DXF')],
 [('Bodies/أجسام','New body|Linked copy|Link dimensions|Move • Rotate|Mirror'),('Pattern/تكرار','Linear pattern|Circular pattern'),('Boolean/عمليات','Fit slot|Union|Subtract|Intersect'),('Output/إخراج','STEP')]]
SHORT={'Smart Dimension':'Dimension/أبعاد','Linear Pattern':'Linear/خطي','Circular Pattern':'Circular/دائري',
       'Move component':'Move/تحريك','Fix or float':'Fix/تثبيت',
       'Reference plane':'Plane/مستوى','Convert entities':'Convert/تحويل',
       'Rectangle':'Rect/مستطيل','Artwork':'Artwork/زخرفة','Move • Rotate':'Move/تحريك','Wood Base':'Board/لوح',
       'Linear pattern':'Linear/خطي','Circular pattern':'Circular/دائري','New assembly':'New/جديد','Blender .blend':'Blender'}

def tool(w,label,fn,small=False):
    key=label.split('/')[0]
    b=W.QToolButton()
    b.setToolButtonStyle(Q.ToolButtonTextUnderIcon)
    b.setIcon(icon(key,'#5cdec9' if key in ('Finish','Artwork','Extrude','Wood Bend') else '#bfd5e2'))
    n=18 if small else 23
    b.setIconSize(C.QSize(n,n))
    b.setText(w.t(SHORT.get(key,label)))
    b.setToolTip(w.t(label))
    b.setAccessibleName(w.t(label))
    b.setMinimumWidth(42 if small or w.tab==1 else 61)
    b.setCursor(Q.PointingHandCursor)
    b.clicked.connect(lambda checked=False:w.run(fn))
    return b

def arrange(w):
    todo=dict(w.buttons)
    def group(name,widgets):
        if not widgets:return
        box=W.QFrame();box.setObjectName('group')
        col=W.QVBoxLayout(box);col.setContentsMargins(4,0,5,0);col.setSpacing(1)
        line=W.QHBoxLayout();line.setSpacing(1)
        for b in widgets:line.addWidget(b)
        col.addLayout(line)
        caption=W.QLabel(w.t(name));caption.setAlignment(Q.AlignCenter);caption.setObjectName('section')
        col.addWidget(caption)
        w.actions.addWidget(box)
    if w.tab==1:group('Plane/مستوى',[w.planes])
    for name,keys in GROUPS[w.tab]:
        group(name,[todo.pop(k) for k in (keys.split('|') if keys else list(todo)) if k in todo])
    group('Tools/أدوات',list(todo.values()))
    w.actions.addStretch()
    w.actions.parentWidget().setMinimumWidth(w.actions.sizeHint().width())
    w.strip.horizontalScrollBar().setValue(0)

def shell(w,example):
    w.treeTitle.setText(w.t('FEATURE TREE/شجرة التصميم'))
    w.search.setPlaceholderText(w.t('Search features…/بحث في الشجرة…'))
    logo=W.QLabel('Z')
    logo.setStyleSheet('font:italic 900 29px Arial;color:#3cc8b6;padding:0 9px')
    logo.setToolTip('Zayed Studio  ·  0.48')
    w.head.addWidget(logo)
    for label,fn in [('New/جديد',w.new),('Open/فتح',w.open),('Save/حفظ',w.save),('Save as/حفظ باسم',lambda:w.save(True)),('↶',lambda:w.history(False)),('↷',lambda:w.history(True))]:
        b=w.button(w.head,label,fn,'quick')
        b.setToolTip({'↶':w.t('Undo/تراجع'),'↷':w.t('Redo/إعادة')}.get(label,w.t(label)))
        b.setAccessibleName(b.toolTip());b.setText('')
        b.setIcon(icon(label.split('/')[0]));b.setIconSize(C.QSize(19,19))
    w.fileTitle=W.QLabel()
    w.fileTitle.setMaximumWidth(162)
    w.fileTitle.setMinimumWidth(70)
    w.head.addWidget(w.fileTitle,1)
    if w.d:w.caption()
    w.choices=[]
    for i,label in enumerate(['Model/مجسمات','Sketch/اسكتش','Curves/منحنيات','Surfaces/أسطح','Fabrication/تصنيع','Export/تصدير','Assembly/تجميع','Bodies/أجسام']):
        b=w.button(w.tabs,label,lambda i=i:w.ribbon(i),'tab')
        b.setCheckable(True);w.choices.append(b)
    w.tabs.addStretch()
    b=w.button(w.tabs,'Examples/أمثلة',example,'quick')
    b.setToolTip('Loft')
    w.button(w.tabs,'AR  ·  EN/EN  ·  AR',w.language)
    for label,k in [('ISO','iso'),('Top/علوي','top'),('Front/أمامي','front'),('Right/جانبي','right'),('Fit/احتواء','fit')]:
        w.views.addWidget(tool(w,label,lambda k=k:w.v.view(k),True))
    for label,fn in [('Grid/شبكة',w.v.gridToggle),('Dims/أبعاد',w.dimToggle),('Panels/لوحات',w.panels)]:
        w.views.addWidget(tool(w,label,fn,True))

def filter_tree(w):
    query=w.search.text().strip().casefold()
    def visit(node):
        children=[visit(node.child(i)) for i in range(node.childCount())]
        show=query in node.text(0).casefold() or any(children)
        node.setHidden(not show)
        if query and any(children):node.setExpanded(True)
        return show
    for i in range(w.tree.topLevelItemCount()):visit(w.tree.topLevelItem(i))

def dimension_card(w,form,label,value,angle=False,unitless=False):
    box=W.QFrame();box.setObjectName('bar')
    layout=W.QVBoxLayout(box)
    layout.setSpacing(4);layout.setContentsMargins(8,7,8,7)
    layout.addWidget(W.QLabel(w.t(label)))
    row=W.QHBoxLayout()
    spin=w.spin(value,angle=angle);spin.setSuffix('°' if angle else '' if unitless else ' mm')
    spin.setFixedWidth(119)
    spin.setAlignment(Q.AlignCenter)
    row.setSpacing(6)
    slider=W.QSlider(Q.Horizontal)
    slider.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
    slider.setMinimumWidth(30)
    limit=max(10.,abs(value)*2)
    slider.setRange(-1000 if value<=0 else 0,1000)
    slider.setValue(round(value/limit*1000))
    def sync(n):
        with C.QSignalBlocker(slider):slider.setValue(round(n/limit*1000))
    spin.valueChanged.connect(sync)
    slider.valueChanged.connect(lambda n:spin.setValue(n*limit/1000))
    row.addWidget(slider,1);row.addWidget(spin)
    layout.addLayout(row);form.addWidget(box)
    return spin
