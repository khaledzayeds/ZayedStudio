"""Workspace navigation and reserved command slots. IDs 0..17 are used by tools."""
SPACES=[
 ('Design/التصميم',[1,0,3,2,8,4,7,14,9,10,11,12,13,15,16,17]),
 ('Assembly/التجميع',[6,18,19,20]),
 ('Slicing/الشرائح',[21,22,23,24,25]),
 ('Nesting/توزيع الألواح',[26,27,28]),
 ('Manufacture/التصنيع',[5,29,30,31])]
MORE=[
 ('Mates/العلاقات','Distance mate|Angle mate|Parallel mate|Width mate|Hinge mate|Slider|Ball joint|Gear mate|Limit travel|Mate references'),
 ('Joinery/التعشيقات','Finger joint|Half lap|Dovetail|Mortise and tenon|Dogbone|Joint clearance|Batch joints'),
 ('Motion/الحركة','Motion study|Assembly sequence|Collision during motion|Exploded steps|Parts list'),
 ('Slice setup/إعداد الشرائح','Link design|Import STL|Parallel slices|Horizontal slices|Angled slices|Radial slices|Waffle grid|Stacked layers|Thickness|Spacing|Count|Slice preview'),
 ('Shape/تشكيل','Wave brush|Smooth brush|Mask|Pattern layer|Image relief|Text relief|Outer profile|Straight trim|Arc trim|Circle trim|Flat zone'),
 ('Supports/الدعامات','Add shelf|Shelf slots|Back rails|Back panel|Individual brackets|Alignment pins|Mounting holes|Fasteners'),
 ('Edit slices/تحرير الشرائح','Slice list|Isolate slice|Local offset|Edit contour|Gizmo|Grain direction|Rebuild slices|Number slices'),
 ('Build guide/دليل التركيب','Assembly order|Exploded slices|Step preview|Slice labels|Assembly guide|Send to nesting'),
 ('Sheets/الألواح','Add sheet|Stock library|Offcuts|Grain lock|Margins|Part spacing|Sheet quantities|Material groups'),
 ('Layout/التوزيع','Auto nest|True shape|Rotate part|Lock part|Fill gaps|Common line|Manual nesting|Update layout'),
 ('Review/المراجعة','Sheet utilization|Overlap check|Out of bounds|Part labels|Remnants|Sheet report'),
 ('Laser/الليزر','Layer mapping|Cut order|Kerf preview|Lead in|Power and speed|Test coupon|Laser simulation|SVG export'),
 ('CNC/الفريزة','Tool library|Profile path|Pocket path|Drilling|V carving|Holding tabs|Toolpath simulation|Post processor|G-code'),
 ('Costing/التكلفة','Material prices|Machine time|Labor|Waste|Quotation|Bill of materials')]
RESERVED={
 0:'Variable fillet|Helix cut|Split line|Scale body|Hole pattern',
 1:'Centerline|Construction plane sketch|Slot by arc|Conic|Sketch block|Sketch diagnostics',
 2:'Helix|Spiral|Projected curve|Composite curve|Intersection curve|Curve through points',
 3:'Boundary surface|Fill surface|Trim surface|Extend surface|Offset surface|Knit surfaces|Freeform|Curvature analysis',
 4:'Bent lamination|Grain map|Living hinge library|Panel labels',
 6:'Subassembly|Replace component|Component pattern',
 8:'Bend allowance|Bend table|Bend relief|Corner relief|Flat pattern DXF',
 14:'Minimum distance|Wall thickness|Draft analysis|Zebra stripes'}
# Reuse the same command factories across contexts instead of cloning geometry.
LINKS={18:(6,'Mate faces|Link dimensions|Slot mate|Concentric|Rigid link'),19:(6,'Smart Joinery|Slot mate|Add panel'),
       20:(6,'Drive joint|Joint preview|Interference|Explode'),26:(5,'Prepare for laser'),
       29:(5,'Prepare for laser|DXF'),31:(4,'Cost')}
PRIORITY={1:'Sketch|Line|Rectangle|Circle|Arc|Spline|Bezier|Smart Dimension|Trim|Offset|Mirror|Linear Pattern|Circular Pattern|Relations|Picture|Normal|Snap|Finish|Cancel',
          0:'Extrude|Cut|Revolve|Sweep|Loft|Fillet|Chamfer|Shell|Draft|Linear pattern|Mirror|Reference plane|Wood Base',
          6:'Insert part|Move component|Mate faces|Link dimensions|Slot mate|Concentric|Rigid link|Fix or float|Smart Joinery|Interference|Explode',
          4:'Wood Base|Wood Bend|Add bend|Living Hinges|Fold|Unfold|Fold study|Hinge lab'}
