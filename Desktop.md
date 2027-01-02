# Zayed Studio · Desktop 0.56 · first UI delivery

Use Design, Assembly, optional Slicing, Nesting and Manufacture to change workspaces. Slicing currently has no working tools. Nesting exposes the existing laser preparation command. No geometry or file-format changes in this delivery.

Use New Sketch or select a plane in the tree to see sketch tools. Finish returns to modeling. Features → More includes Loft, Sweep, Revolve and submenus for Surfaces, Curves and Direct Editing. Press S on the canvas or click Search commands to find an action. Show upcoming tools reveals a separate Roadmap menu. Its entries are inactive.

The left Model tree groups assembly results separately from source bodies. Click the arrow beside a body for its sketches and features. The adjacent Properties page holds command settings.

## Linking an assembled model

Open an FCStd project normally or drop one onto Start-Zayed-Studio.cmd. In Assembly → Link dimensions choose Driver and Target on different features. Set Scale and Offset in mm, review the predicted target and apply. Edit the driver to change a linked target. Select the target and check Remove expression to detach it. Check the displayed formula before removing an existing expression.

For panels already in position, use Assembly → Mate faces. Select two opposing flat faces and click Keep position. Review the U and V references, gap and rotation before applying. A unique flush outer side along an axis becomes a guide. Other axes keep their center-relative offsets. Opposing surfaces need not touch. Use Interference to check the entire assembly after edits.

The six-panel training file uses seven dimensional expressions and five face mates. Adjust Width and Height of the Base sketch. Wall height, roof gap and thickness allowances are fixed in this example.

## Send to Assembly

Finish sketching. In Design choose Send to Assembly and check independent, extruded bodies in the left panel. Click a visible solid to toggle it, or use the list for overlapping bodies. Separate components gives each checked body its own placement. Rigid group moves all checked bodies with the first checked body in list order. Apply keeps the body history in this document. Undo reverses one send. Use Assembly → Move component to position the result.

Numeric placement does not solve contact constraints after resizing neighboring panels. This workflow does not create separate files or synchronize an external Insert part. Already consumed bodies are excluded. When no new eligible bodies remain, the command opens Assembly.

## Sketch relations

In Sketch, finish the active drawing tool and click a segment. Ctrl-click a second segment or endpoint. Properties on the left lists applicable relations by geometry type. The solver checks the choice on apply. Click a relation badge and press Delete to remove it. Manage constraints also works when zoom or crowded dimensions hide a badge.

Blue geometry can still move, green geometry is constrained, orange marks the selection. The DoF count describes the entire sketch. Drag a dimension to place it or double-click to edit. Line and arc alignment guides help position points without creating a permanent relation. Hold Alt to bypass snapping.

## Editing a moved part

Select a sketch in Model, finish any open sketch session, then choose Assembly → Move. The sketch follows the component during preview. Apply or cancel, then double-click the sketch in Model to edit it in the displayed orientation. Measurements and drag handles refer to the original sketch coordinates. A rigid follower travels with its leader.

Direct Editing → Move uses the moved position for the original profile when Include original is off. Linked copies and multi-instance patterns keep the editable sketch on their master. The project stores one driving sketch. Its displayed frame is resolved again when the document opens.

## Five workspaces

- **Design** holds Sketch, Features, Surfaces, Curves, Sheet Metal, Wood, Direct Editing, Evaluate and specialist groups.
- **Assembly** works in the current document. Send to Assembly opens this workspace without copying the current part. Use Insert part to add another file. New assembly is a separate command.
- **Slicing** reserves controls for slice setup, shaping, supports, editing and assembly guides. The red Send to Slicing button has no geometry transfer yet.
- **Nesting** separates stock, layout and review. Prepare for laser opens the existing flat output workflow. Automatic nesting is reserved.
- **Manufacture** groups exports, laser, CNC and costing. Cost opens the existing pricing tool.

Choose a workspace, then a group. Use the horizontal scrollbar or the ☰ menu on the group row to see every command in that group. The red dot indicates planned or partial functionality. Hover for details. A planned button only reports its status. The desktop uses its own vector icons. English is the default. AR · EN switches languages. Some planned command titles remain in English.

## Sketch a part

1. Choose **Design → Sketch → Sketch**. Hover over a plane and click it or its label. Top is XY, Front is XZ and Right is YZ. Esc dismisses the chooser. Tree planes also work. To sketch on a flat face, select it on the model and pick a drawing tool directly.
2. Draw a rectangle. Use Dimension or Relations to constrain it. Finish sketch is also pinned at the bottom.
3. Use **Features → Extrude**. Inspect the preview, then Apply. Select a flat face, draw a circle, finish and use Cut.
4. Switch between Model and Properties in the left pane. During Extrude or Cut previews you can inspect the tree without losing the settings. Apply, Cancel or Esc returns to the tree. Double-click a sketch to edit it.

Sheet Metal → New sheet creates the existing parametric example. Smart Joinery is also searchable under Tab and Slot. The full sheet-metal workflow is incomplete.

## Moving connected parts

- Choose **Assembly → Rigid link**. Pick the leader and then a free follower in the viewport. Apply preserves their current relative position and orientation. Repeat with another part to build a chain. Use the visible result when attaching another part. A cycle or a second parent is rejected.
- Use **Move component** on any member. The arrows and rotation fields move the whole branch from its root. The preview transforms the existing display meshes, including score lines. Apply commits the change in one undo step. **Fix or float** acts on the root. To move only a mounted part relative to its parent, edit its mate. A rigid link has no adjustable travel.
- **Drive joint** controls a movable mate. Rigid descendants follow along. **Interference** checks the assembled positions. Run it after moving the group, since free placement does not prevent contact with other groups. Unchanged pair results can be reused until a shape or placement changes.
- **Smart Joinery** creates new tabs and slots on selected geometry. **Slot mate** locates two existing features. **Rigid link** preserves an arrangement without cutting or aligning anything.

## Assembly → Slot mate

1. Sketch a plate on Top, extrude 3 mm and cut a 6.2 × 3.2 mm rectangular opening through it. In a new body, sketch a 6 × 3 mm rectangle away from the plate and extrude 18 mm.
2. Choose **Slot mate**. Click the flat end of the tongue, then click the broad **exit** face of the plate beside the desired hole. The nearest eligible opening on that face is selected. Check the highlighted position.
3. Choose **Move tab** to hold the plate still. The default moves the slotted body. Use **Flip 180°** if needed. Zero protrusion makes the end flush. A positive value projects past the exit.
4. Check the two total gaps (0.2 mm each here, or 0.1 mm per side). Set **Min. gap** to 0.1 mm and apply. Select the Slot result in the tree to edit the fit. To change which body moves, undo and recreate the mate.

Use single solids and straight, non-square rectangular features. This rigid mate positions existing geometry. **Side limit** defaults to zero and is intended only for measured side protrusions. It does not change the material, compensate kerf or establish a safe press fit. Check a sample first. The preview checks just the selected pair. Run **Interference** on the complete assembly before export.

## Model view walkthrough

Start with [the two-curve example](Tests/Surface38.FCStd). Double-click the surface in the tree. The editor reveals the two section curves. Click a section button, then click the replacement curve. For a new loft, choose sections in order. Use **+ Section** for more profiles. Drag empty space to orbit, right-drag to pan, scroll to zoom and press **Fit** to include the preview. Use the green check to apply or the red cross to discard.

1. **Curves** · Select Spline 3D, Bezier or Polyline 3D, set the plane and offset and click to place points. Select a point number and drag a coloured arrow to move it in 3D. Hold Shift to round to whole millimetres or type XYZ. For explicit entry select New XYZ before entering another point. Orbit if the view is edge-on to the drawing plane.
2. **Surfaces** · For a skin between two curves choose Surface loft or Ruled surface. For a path-based surface pick the profile first, then the path. Edge or sketch takes one model edge or a whole sketch/curve. Face perimeter takes the outer wire only. Use Planar face for a closed planar loop. Check reference selection after topology changes.
3. **Model** · Loft and Sweep require closed profiles for solids. In Revolve choose the global axis and click the angle label. Move section moves free sketches in XYZ, previews directly linked forms and leaves the original untouched until Apply.
4. **Assembly** · For Mate faces choose a fixed planar face followed by the moving face. Concentric uses cylindrical walls. Orange marks the fixed reference, teal marks the moving one. The translucent source stays selectable while the preview shows the proposed placement. Click the labels for exact offsets or drag the arrows. Drive joint moves the linked branch. Joint preview remains temporary.
5. **Bodies** · Select target and tool from the model for Union, Subtract, Intersect and Fit slot. Move, linked copies and linear patterns use draggable XYZ steps. Mirror and circular pattern use the same panel.
6. **Placement** · Insert part previews the independent solids. Clicking an existing face positions the bounding box centre at the picked point. For Panels from drawing, select the orange active panel via the model or the thumbnail list. Change its plane, rotation and XYZ. Assign each placement yourself. Apply creates the actual sketches and extrusions.

جرّب [ملف المنحنيين](Tests/Surface38.FCStd). افتح السطح بدبل كليك، واختار المقطع اللي عاوز تغيّره ثم اضغط على المنحنى. في رسم المنحنيات اضغط رقم النقطة واسحب الأسهم، أو اكتب الإحداثيات. مع Shift هتقدر تقرّب لأقرب ملليمتر. في التجميع اختار الوجه الثابت وبعدين المتحرك. اضغط المقاس للتعديل، وجرّب Fit عشان تشوف المعاينة كلها. [صور ونتائج الاختبارات](Tests/Scene38.md).

## Editing in the model view

Smart Joinery, Fillet, Chamfer, Shell, Draft, sketch Extrude, sketch Cut and Wood Bend use the side panel. Click a displayed dimension to enter a value. Drag to orbit and scroll to zoom. Use the green check to apply, or the red cross or Esc to cancel. Invalid previews disable Apply. For edges and faces, click the geometry directly or use the list if the reference is hidden.

في أوامر التعشيق والحواف والتفريغ والميل والبثق والقطع من الاسكتش وثني الخشب، اضغط على المقاس فوق المجسم لتعديله. اسحب بالبكرة للدوران ولف العجلة للتقريب. علامة الصح للتطبيق والإلغاء بالزر الأحمر أو Esc.

## Smart Joinery

1. Position two separate solids so the narrow end of the rib rests **flush** on a planar face. Use **Mate faces** if needed. For existing overlap, use **Bodies → Fit slot** instead.
2. Open **Assembly → Smart Joinery**. Click the long lower edge of the rib, then an exposed area of the receiving face. The lists also work for hidden edges. The orange and turquoise parts preview the connection in place. Turn on **Exploded preview** to separate them for inspection. Click a numbered marker on the model to omit or restore that tab and its matching slot. The remaining positions stay fixed. At least one tab must remain. Reduce the count with care because exclusions refer to position numbers.
3. Start and End reserve margins before equal spacing. Reverse swaps them. Width is per tab, measured on the centre arc for annular ends. Depth defaults to through stock. Blind cuts require a separate machining workflow. Relief Ø adds circular corner cuts on straight slots.
4. Total gap changes the slot in both dimensions. Loose (+0.20 mm) and Press (−0.05 mm) are trial values. Press deliberately models interference. Test coupons on the actual stock. Custom permits an explicit fit.
5. For straight, perpendicular stock choose **Captive nut** for a central bolt and nut pocket between an even number of tabs. Measure the bore and nut first. **Wedge keys** adds projecting tabs and separate tapered keys scaled from the rib thickness. Allow access behind the plate. Create a new joint when switching to or from keys. These are geometric trials, with no load or insertion simulation.
6. Apply, then double-click the joint or choose **Edit joint** to adjust it or suppress it. Deleting either result removes the pair after dependency confirmation. Undo restores them. Recheck references after topology changes.
7. For flat parts use **Export → Prepare for laser**. Enter the full measured kerf once. Outer paths expand by half, inner paths shrink by half at layout time. Leave zero for external compensation. Check small features, minimum bridges and clearances before cutting.

من **تجميع ← تعشيق ذكي** اختار حافة اللوح الملامسة وبعدين الوجه المستقبِل. اضغط رقم أي لسان على المجسم لاستبعاده مع فتحته أو اضغطه تاني لإرجاعه. تقدر تفعّل المعاينة المفككة. الخلوص بيغيّر مقاس الفتحة، وتعويض الليزر مكانه تجهيز القص. اضغط مرتين على الوصلة للتعديل أو الإيقاف. [تجربة الواجهة](Tests/Panel37.md).

## From a 2D drawing to separate components

1. In a new part choose **Assembly → Panels from drawing**. Pick a cut-only SVG or DXF. Use closed, non-touching contours. Remove dimensions, engraving and construction paths before import. Nested outlines are treated as openings and islands.
2. Check the thumbnail and size for each piece. Set material thickness, names and planes. XYZ locates the centre of the profile bounding box at the start of the extrusion, before the in-plane rotation. XY grows along +Z, XZ along −Y, YZ along +X. The default positions reproduce the sheet centred at the origin.
3. **Apply** creates one Vector Sketch and Extrude per piece in one undo step. In the inspector **Place panel** changes the origin, angle and plane. **Edit Vector Sketch** changes the drawing, **Edit operation** changes depth. **Bodies → Link dimensions** can link panel depths. This does not resize slots embedded in a DXF.
4. **Export → Prepare for laser** extracts the parts from the current solids. Check scale, spacing, stock and kerf before cutting.

من **تجميع ← ألواح من رسم** اختار ملف قص بمسارات مقفولة. راجع المقاسات وحدّد الاسم والاتجاه ومركز كل قطعة في مستوى بداية البثق. مواضع التجميع يحددها المصمم. بعد التطبيق تقدر تعدّل موضع كل لوح أو رسمه أو عمق البثق من الشجرة. [تقرير التجربة وجدول المواضع](Tests/Design35.md).

## Insert a part or derive a new one

**Assembly → Insert part** brings STEP solids or visible FCStd solids into the active document. Set an offset in world coordinates. Inserted items are independent solids. If the source document is open, the current in-memory geometry is used. Use **Bodies → Linked copy** for further copies in this document.

Select a planar face and click **Convert face** in the inspector. Zayed Studio creates a new body with a sketch linked to the entire face including holes. Finish and extrude to build a matching part. Change the original dimensions to adjust the outline or draw additional geometry on the new sketch. Inspect face references after edits that change topology.

من **تجميع ← إدراج قطعة** اختار ملف STEP أو FCStd وحدّد الإزاحة. النسخة مستقلة عن الملف الخارجي. لإنشاء قطعة على وجه قائم اختار الوجه المستوي واضغط **تحويل الوجه** ثم **إنهاء** و**بثق**. عدّل أبعاد الحدود الأصلية من القطعة الأولى.

## Linked design and flat stock

Use **Bodies → Link dimensions** to drive a length or a linear sketch constraint from a different feature. Choose the driven field, then the driver. The equation is driver × factor + offset in mm. To return to local editing choose the driven field and **Unlink**. Recompute and undo use the project's native expressions.

Use **Bodies → Linked copy** for a new tree entry with its own translation and rotation. The source remains visible. Adjust the placement with **Edit operation** in the inspector. For a fit, position the mating tab so it intersects the plate. In **Bodies → Fit slot**, choose the plate as target and the tab as tool. The overlap cuts the target and both pieces remain available. This command does not generate fingers on separated or touching faces.

**Export → Prepare for laser** reads visible solids. Enter sheet width, height, stock thickness and gap, then click **Arrange**. Inspect the contours and export DXF or SVG. Use one thickness at a time. This first version supports flat through-cut parts with straight or cylindrical walls. Blind pockets and curved stock require different operations. Curves are approximated using a 0.025 mm deflection setting. The layout uses rectangles and optional quarter turns on one sheet. A failed fit is not proof that no better layout exists. No kerf or material direction is inferred.

من **أجسام** اربط الأبعاد بين عمليتين، واعمل **نسخة مرتبطة** ليها موضع مستقل. في **فتحة تعشيق** اختار اللوح المستهدف وبعده الجسم المتداخل. من **تصدير ← تجهيز الليزر** أدخل أبعاد الشيت والسمك والفاصل، اضغط **توزيع** وراجع الفتحات قبل التصدير. الملفات بالمقاس الاسمي من غير تعويض عرض القطع.

## Drag a mounted part and move two joints together

Open [Motion32.FCStd](Tests/Motion32.FCStd), select **Concentric** in the tree and choose **Assembly → Drive joint**.

- Drag a visible moving part in the viewport along the projected axis. If the axis points straight at the camera, drag up or down. For **Cylindrical**, hold Shift while dragging horizontally to rotate. **Revolute** uses horizontal drag directly.
- The moving branch follows the selected mate. To change a downstream joint at the same time, choose it from the second drive list and enter its absolute angle or travel. Disabled fields indicate a locked axis. Additional joints keep their relative poses.
- **Apply** checks intermediate positions from the saved pose to the requested one. It follows a straight interpolation in joint values, independent of the mouse trajectory. A blocked move reports the sampled percentage and the conflicting pair. Shorten large moves requiring more than 360 intervals. Undo restores both drives together.

افتح العينة وحدّد علاقة المحور من الشجرة واختار **تحريك المفصل**. اسحب الجزء المتحرك للإزاحة أو اسحب أفقيًا مع Shift للدوران. من القائمة التانية اختار علاقة الغطاء واكتب الإزاحة. لو حصل تداخل أثناء فحص المسار هتظهر النسبة واسم القطعتين.

## Assembly → Drive joint

Open [Drive31.FCStd](Tests/Drive31.FCStd) or make a pair using **Mate faces** or **Concentric**. Select its mate in the tree. Choose **Drive joint** in Assembly or in the inspector. The original mate is also the editable joint, so old projects need no conversion.

1. Choose **Cylindrical** (spin and slide), **Revolute** (spin only) or **Slider** (slide only). Planar mates slide along the fixed face normal. Concentric mates use the cylinder axis.
2. Set Min and Max. Drag the sliders or type absolute values in degrees and mm. A disabled axis stays at its saved value. If a limit excludes the current value, correct the range or position before applying.
3. Watch the moving branch. A conflict at the displayed position blocks Apply. Cancel discards the preview. Apply stores the mode, limits and position on the selected mate in one undo step. Save the project normally.

The native solver includes all joints in the selected branch in one temporary document. The saved project retains Zayed mate properties. Movement checks compare the branch against visible stationary solids and the secondary moving branch against the rest of the primary branch. Sampling at up to 1 mm or 3° per joint per interval can miss thin obstacles. Hidden objects, forces and closed loops are outside this check. See [test scope](Tests/Motion32.md).

حدّد نوع الحركة والحدود واسحب المؤشر أو اكتب قيمة دقيقة. **تطبيق** بيحفظ الوضع والحدود على نفس العلاقة، وبعدها احفظ المشروع. فحص المسار على مراحل وممكن يفوّت عائق رفيع. **معاينة الحركة** متاحة للتجارب المؤقتة.

## Assembly → Joint preview (experimental)

Finish any active sketch. Open **Assembly → Joint preview** and choose **Wheel** (spin and slide), **Hinge** (spin) or **Drawer** (slide). Move the enabled sliders to try different poses. Values are relative to the starting pose. Close the dialog to return to your model.

To try your own pair, select a **Concentric** or **Mate faces** feature in the tree first. The preview isolates the pair. Concentric uses the fixed cylinder axis. Mate faces tries sliding along the fixed face normal. The demo ranges are in degrees and mm and are independent of real travel limits. The preview does not test collisions or move downstream parts. It adds no persistent joint to the project.

من تبويب التجميع افتح **معاينة الحركة** واختار عجلة أو مفصلة أو درج. لتجربة قطعتين من مشروعك، حدّد علاقة التجميع من الشجرة قبل فتح الأداة. الإغلاق بيرجعك للوضع الأصلي. المعاينة مؤقتة ومفيهاش فحص تصادم أو حدود مشوار فعلية.

See [solver trials](Tests/Motion30.md) for runtime requirements and test scope.

## Assembly → Concentric

Create two separate solids in one part, each with a cylindrical surface. Use **Bodies → New body** for the second solid. Select the reference part and choose **Assembly → Concentric**. Choose the fixed and moving parts and their cylinder walls by face number, diameter and axis midpoint (X, Y, Z). The dialog prefers a bore on the fixed part and an outer wall on the moving part. Check the preview, especially when several holes have the same diameter.

At zero offset the midpoints of the two cylindrical spans coincide. **Axial offset** is a signed distance in mm along the reference axis. **Rotation** sets the twist in degrees. **Reverse axis** swaps the moving part's ends. Apply and double-click the resulting mate to edit it. Changing the hole position updates the shaft. The diameter difference is an absolute value, not a fit tolerance. Only the selected pair is checked for overlap. Contact, other parts and free mechanical motion are not solved.

افتح [عينة العجلة والمحور](Tests/Axle29.FCStd). من الشجرة اضغط مرتين على **Concentric** لتعديل الإزاحة والدوران وعكس الاتجاه. عند الصفر بيتطابق منتصف طول السطحين الأسطوانيين. اختار الجدار الأسطواني للفتحة والعمود حسب القطر ومكان المركز. فرق القطر المعروض قيمة مطلقة، ومش ضمان لخلوص التصنيع.

## Assembly → Mate faces

1. In the same part, create two separate solids. Use **Bodies → New body** before drawing the second piece. Both pieces must be visible and each must contain one solid. Select the reference part or a flat face on it.
2. Choose **Assembly → Mate faces**. Stay in the existing document. **New assembly** opens the separate rectangular panel workflow.
3. Choose the fixed part, moving part and one flat face on each. Face labels include the normal direction and area. The tool centres the two face centroids and points their normals in opposite directions. The preview moves the second part. U and V move along the reference face axes, Gap moves along its outward normal and Rotation turns around that normal.
4. Apply, then double-click the mate in the feature tree to revise it. To stack another piece, choose the resulting mate as the fixed reference. Edit original dimensions in the source features. The mounted result replaces the moving part in the viewport and STEP output. Delete the mate to restore the source.

This first planar placement tool checks solid overlap for the selected pair only. It does not check contact, structural stability or other parts. Face numbering can change after topology edits. Verify references after changing a profile. No concentric mates, joint motion or automatic joinery in this tool yet.

ارسم جسمين في نفس الملف باستخدام **Bodies → New body** للجسم الثاني. اختار **Assembly → Mate faces** وحدد القطعة الثابتة والمتحركة ووش مستوٍ لكل واحدة. راجع المعاينة واضبط الإزاحة والمسافة والدوران ثم **Apply**. لتثبيت قطعة ثالثة اختار نتيجة التركيب كقطعة ثابتة. دبل كليك على عملية التركيب لتعديلها.

### Separate solids and viewport speed

**Vector Extrude** on a free sketch and **Vector Cut → Through all** on a rectangular block now count separate solids before Apply. For multiple solids, enable **Keep largest solid only** to keep just the largest connected piece by volume. This is off by default. Double-click the operation and clear the checkbox to restore everything from the sketch. The option does not add bridges. In a cut, the largest remaining piece is usually the surrounding board. Check the result before exporting.

The viewport builds a mesh directly from the planar boundaries of these straight prisms and reuses it while the CAD shape is unchanged. Other operations, including blind cuts, use the CAD mesh. Cache data is not stored in the project. Opening existing models can still take time.

في البثق المستقل والقطع النافذ في لوح مستطيل، لو الناتج أكتر من جسم هتلاقي عدد الأجسام قبل التطبيق. فعّل **Keep largest solid only** لو عايز تحتفظ بأكبر قطعة فقط. في القطع غالبًا دي هتبقى اللوح الخارجي. الاختيار بيستبعد الأجزاء المنفصلة من الناتج من غير ما يضيف وصلات. دبل كليك على العملية وشيل العلامة لاسترجاع باقي الأجزاء من الاسكتش.

## Vector Sketch

1. In a new part, choose **Sketch → Import Vector** for a standalone profile. Pick Top, Front or Right first if needed. Auto uses Top. To cut a board, select its flat face **before** importing. The command is also available in Model.
2. Choose a 2D SVG or DXF. Convert text and effects to curves first. X and Y are millimetres relative to the centre of the face bounds or the plane origin. **Fit inside board** centres the design inside the face bounding box. Check the preview for holes and irregular boundaries.
3. Drag to move, drag a corner to resize, drag with the right button to rotate, scroll to zoom and drag with the wheel to pan. Click inside a contour to include or exclude it. **All** uses alternating fill, **Outline** keeps only outer boundaries, **Details** removes the outer boundaries. The teal area becomes material for Extrude or waste for Cut. The editor reports excluded open or invalid contours. Use **Artwork** for open engraving paths and laser layer assignments.
4. For control points, enable **Edit points**, click inside a contour, zoom and drag an anchor or handle. **Undo point** reverses the latest point change. Width and height scale the original import frame. Edits can move points beyond that frame.
5. **Finish Sketch** creates a linked vector profile. Select it and click **Extrude** or, for a face, **Cut**. Set the depth or use **Through all** for cuts. Double-click the sketch or operation in the tree to edit it. Different islands may create detached solids. Check the solid count before cutting stock.

The project embeds the paths and the selection. Vector Sketch is separate from the dimension constraint solver. The editor preserves SVG cubic Béziers and converts quadratics to equivalent cubics. DXF and other curves use sampled linework. The CAD solid uses polygonal boundaries. The initial sampling tolerance is about 0.035 mm at import size and scales with resizing. Very fine details need inspection. Through cuts on rectangular stock use a planar difference and require the selected regions to fit inside the stock.

في بارت فاضي اختار **Sketch → Import Vector**، أو اختار وش مستوٍ الأول لو هتقطع لوح. حرّك الرسمة بالسحب، كبّرها من الأركان ودوّرها بالزر اليمين. اضغط جوّه أي محيط لإضافته أو استبعاده. **Outline** للمحيط الخارجي و**All** لكل التفاصيل. فعّل **Edit points** واضغط داخل محيط لتعديل نقطه. بعد **Finish Sketch** اختار **Extrude** للبثق أو **Cut** للقطع. راجع عدد الأجسام المنفصلة قبل التصنيع. للنقش واختيار طبقات الليزر استخدم **Artwork**.

## Board finishes and tool windows

Open [the oak sample](Tests/Oak25.FCStd) and select **Wood Base** in the tree. For an ordinary extrusion, select its face and choose **Fabrication → Board** first. Pick **Birch plywood**, **Oak**, **Walnut** or **MDF**, set **Grain angle** (0–180° for directional materials) and press **Apply**. Leave thickness and kerf unchanged for a finish-only comparison. MDF has no directional grain.

The viewport uses locally generated, repeating textures and three camera-relative lights. The appearance is a design preview. It does not simulate burn depth or reproduce an individual sheet. Flat cut walls are shaded darker. Assemblies retain per-panel colours with a plywood pattern. Fold study carries the pattern with the flat sheet. The static folded view uses an approximate projection that may have seams at bends. Tool previews can still use the blue selection colour. DXF and geometry exports do not embed the viewport textures.

افتح [عينة البلوط](Tests/Oak25.FCStd) واختار **Wood Base** من الشجرة. لو عندك بثق عادي، اختار الوش ثم **Fabrication → Board**. غيّر الخامة واتجاه العروق واضغط **Apply**. سيب السمك وعرض القص زي ما هما لو بتقارن شكل الخامات بس. العروق تقريبية للتصميم، والـMDF من غير اتجاه عروق.

English is the startup language. Use **AR · EN** to switch languages and mirror the panels. Search the **Feature Tree**, select a feature and edit its **Parameters**. Apply a group of sketch dimensions in one undo step. The lower view bar controls orientation, grid, dimensions and panel visibility. Click a visible cube face for a straight-on view outside drawing mode.

الواجهة بتفتح بالإنجليزي. زر **AR · EN** بيبدّل اللغة واتجاه اللوحات. ابحث عن العملية في الشجرة، اختارها وعدّل المقاسات من الخصائص واضغط **Apply**. زر **Panels** بيخفي اللوحتين ويرجّعهم. للاستيراد اختار وش مستوٍ ثم **Sketch → Artwork** أو **Fabrication → Artwork**.

## استيراد الزخارف من CorelDRAW

1. في كوريل حوّل الكتابة والأشكال اللي فيها تأثيرات لمنحنيات. صدّر SVG بحدود واضحة وviewBox أو DXF ثنائي الأبعاد بمقاس 1:1 بالمليمتر. فكّ الرموز والقصاصات والأقنعة قبل التصدير. لو وحدة DXF مش محددة بنفترض المليمتر. الاستيراد بياخد المسارات، مش عرض الفرشة ولا ألوان التعبئة كمناطق حفر.
2. افتح لوح مبثوق واختار الوش المستوي. اضغط «استيراد زخرفة» من الخصائص أو «زخرفة SVG · DXF» في الاسكتش. للاختبار استخدم [النجمة](Tests/Star24.svg) على لوح 180 × 110 × 6 مم.
3. العرض والارتفاع محسوبين من حدود المسارات نفسها من غير هوامش الصفحة. عدّل أي واحد فيهم أو شيل «تثبيت النسبة» للتحكم في كل مقاس لوحده. X وY إزاحة مركز الزخرفة من مركز إطار الوجه المحلي بالمليمتر. الدوران بالدرجات حول مركز الزخرفة.
4. اختار صف لتحديد المسار باللون الأصفر. حدّد لكل مسار قص بالأحمر أو نقش بالأزرق أو تجاهل. المسار المفتوح متاح للنقش والتجاهل. الاسم اللي فيه CUT أو قص بيفترض القص للمسارات المغلقة، والباقي بيبدأ نقش. راجع اختياراتك قبل التطبيق.
5. عدّل عرض النقش وعمقه لمعاينة مجرى سطحي. اضغط «معاينة 3D» قبل «تطبيق». بعد الحفظ تقدر تختار Artwork من الشجرة ثم «تعديل الزخرفة» حتى لو الملف الأصلي اتنقل.
6. «تصدير الوجه DXF» بيصدر حدود الوجه ومسارات العملية المختارة بالمليمتر بطبقات CUT_OUTER وCUT_INNER وENGRAVE. التصدير بالمقاس الاسمي بدون تعويض Kerf. النقش بيتصدر كخط مركز، واضبط قدرة الليزر والسرعة في برنامج الماكينة.

الإصدار الحالي للوح مستوٍ ونتيجة جسم واحد. مش بيدعم CDR مباشر أو صور نقطية أو نصوص حية أو HATCH. المنحنيات بتتحول لخطوط قصيرة بتقريب مستهدف 0.035 مم قبل تغيير المقاس، فراجع الدقة بعد التكبير. الحد الأقصى 8 MB و500 مسار و25000 نقطة. المعاينة الهندسية ممكن تاخد وقت في الزخارف الكثيفة. التصدير للوجه المختار ومش فرد للثنيات.

على تثبيت جديد شغّل `Setup-Artwork.cmd` مرة واحدة مع وجود محرك 26.3 لتنزيل ezdxf وsvgelements في P1/vector_deps. ملفات المكتبات نفسها غير مرفوعة للمستودع.

## منحنيات وتكرار داخل الاسكتش

* من «جديد» اختار «سبلاين» أو «بيزيه» من تبويب الاسكتش. اضغط ثلاث نقط مختلفة على الأقل. السبلاين بيمر بالنقط، وفي بيزيه أول وآخر نقطة طرفين والباقي نقط تحكم. بيزيه هنا مقطع واحد حتى 11 نقطة بما فيها نقطة الإغلاق.
* Enter بينهي المنحنى المفتوح. للإغلاق شغّل الالتقاط واضغط على نقطة البداية بعد رسم ثلاث نقط مختلفة. Backspace بيرجع نقطة وEsc بيلغي الرسم الجاري. ارسم محيط مغلق قبل البثق.
* لتعديل منحنى افتح الاسكتش من الشجرة واسحب المربعات البرتقالي. مربعات السبلاين هي أعمدة التحكم اللي حسبها المحرك، فمكانها ممكن يختلف عن النقط اللي رسمتها. تحرير الماوس بيحفظ الحركة خطوة واحدة في التراجع.
* اضغط جسم العنصر بعيد عن المربعات والأبعاد. استخدم Ctrl أو إطار التحديد لاختيار مجموعة. «تكرار خطي» بياخد خطوة X وY بين كل نسختين في اتجاه واحد. «تكرار دائري» بياخد مركز X وY في محاور الاسكتش وزاوية التوزيع الكلية. 360° بتعمل دورة كاملة بدون تكرار الأصل، والزاوية السالبة بتعكس الاتجاه. العدد بيشمل الأصل.
* راجع المعاينة البرتقالية واضغط OK. اختار الأصل أو نسخة ثم «تعديل التكرار» من الخصائص لتغيير الإعدادات. عدّل شكل الأصل لتحديث النسخ. «فك التكرار» بيحوّل النسخ لعناصر مستقلة ويتيح حذف أي عنصر لوحده. الارتباط بيديره Zayed Studio داخل ملف المشروع.
* التكرار لعناصر عادية مستقلة في نفس الاسكتش. الحد 128 موضع و512 عنصر للمجموعة. راجع تقاطع المحيطات قبل البثق. التكرار المتداخل وعناصر الإنشاء غير مدعومين.

جرّب فتح [لوحة الوردة](Tests/Rosette23.FCStd)، وافتح Sketch، وغيّر قطر أول فتحة في الصف أو اسحب نقطة تحكم البتلة الأصلية على اليمين. استخدم «حفظ باسم» للاحتفاظ بالمثال.

## الثبات والاختبارات

* جرّب تحريك أبعاد فتحة بالماوس وحذف فتحة ثانية أو مجموعة فتحات. الأبعاد المتبقية بتحتفظ بأماكنها، وCtrl+Z بيرجع المحذوف في خطوة واحدة.
* تقدر تربط الفتحات بمستطيل مرسوم بأربع خطوط أفقية ورأسية بأي ترتيب واتجاه. ثبّت حدود اللوح بالأبعاد والقيود قبل الربط.
* شغّل `Test-Engine.cmd` من مجلد المشروع لتشغيل كل اختبارات المحرك في عمليات ومجلدات منفصلة. لتشغيل اختبارات محددة استخدم مثلًا `Test-Engine.cmd stability_engine pattern_engine`. النتيجة بتظهر في الطرفية وبيكون كود الخروج غير صفر عند الفشل. اختبارات الواجهة مستقلة عن الأمر ده.

## فتحات ثابتة من حواف اللوح

1. ارسم مستطيل بأداة Rectangle من (0, 0) إلى (200, 100). ارسم دوائر قطر 8 عند (25, 20) و(175, 20) و(25, 80) و(175, 80) في نفس الاسكتش.
2. افتح «تعديل» واختار «ربط كل الفتحات بالحواف» (Link all holes to edges). لو عايز فتحة واحدة اختار محيطها واضغط «ربط بأقرب حافتين» في الخصائص.
3. اختار الدائرة العلوية اليمين. هتلاقي المسافة من اليمين 25 ومن أعلى 20. عدّل المسافة من الخصائص أو بالدبل كليك على البعد. التراجع مباشرة بعد الربط بيرجع قيود المركز القديمة كلها في خطوة واحدة.
4. ابثق اللوح 10 مم، وافتح الاسكتش من الشجرة وغيّر العرض إلى 300. مركز الفتحة اليمين هيتحرك من 175 إلى 275. الحافتين بيتحددوا وقت الربط وبيفضلوا ثابتين بعد كده.

الربط الحالي لمستطيل واحد موازي لمحاور الاسكتش ودوائر داخلية بإحداثيات قابلة للتعديل، من غير معادلات في الاسكتش. اعمل الربط قبل تدوير الأركان أو شطفها. المسافات من المركز، وبتتقاس في محاور الاسكتش المحلية. راجع عدم تداخل الدواير عند تصغير اللوح.

## تجربة سريعة للرسم بالأرقام

* افتح بارت جديد، اختار مستطيل، واضغط عند أول ركن وحرّك المؤشر ناحية الركن المقابل. اكتب 200 ثم Tab ثم 100 ثم Enter. اختار دائرة واضغط عند المركز واكتب 8.5 ثم Enter للقطر. للخط اكتب الطول ثم Tab ثم الزاوية بالدرجات. تقدر تفضل ترسم بالماوس من غير كتابة.
* أثناء رسم الخط، راقب إشارات المركز والمنتصف والتقاطع والتعامد والتماس. الالتقاط بيساعدك في تحديد الموضع. لو محتاج علاقة تفضل مع التعديل، ضيف القيد المناسب وراجع علامته.
* في تعديل الاسكتش، استخدم Ctrl لاختيار أكتر من عنصر أو اسحب إطار من مكان فاضي. من الشمال لليمين بيحدد العناصر بالكامل، ومن اليمين للشمال بيشمل اللي بيقطعها الإطار. Delete للمسح وCtrl+Z للتراجع.
* حدّد خطين بـ Ctrl واضغط Smart Dimension للمسافة بين متوازيين أو الزاوية بين خطين مختلفي الاتجاه. من «تعديل» استخدم Separation للمسافة العمودية بين نقطة وخط. لو المقاس متحكم فيه بالفعل عدّل القيد الموجود عشان تتجنب التعارض.
* من «تعديل» اختار Fillet للتدوير أو Chamfer للشطف واضغط على ضلع قريب من الركن. الشطف الحالي لركن قائم وبمسافتين متساويتين. مع Extend اختار طرف الخط ثم الحد. مع Trim اضغط الجزء اللي عايز تشيله.
* من العلاقات اختار «تعامد» لخطين أو «تماثل» لنقطتين وبعدهم خط محور مستقل. «تثبيت أو تحرير» بيضيف أو بيشيل قيد التثبيت على العنصر.
* بعد البثق اختار وجه مستوٍ من الجسم ثم «تعديل» ← «تحويل حواف الوجه». بيعمل اسكتش مرتبط بكل حدود الوجه. جرّب بثقه وتغيير عرض الأصل. لو التعديل غيّر عدد الحواف أو ترتيبها، راجع الارتباط.

## أساسيات الاسكتش

* من «جديد» ارسم على «تلقائي» مباشرة أو اختار «علوي» XY أو «أمامي» XZ أو «جانبي» YZ. اسحب المستطيل من ركن لركن والدائرة من المركز للمحيط. كل محيط بيضاف لنفس الاسكتش لحد ما تضغط «إنهاء» أو تبثق. للرسم على وجه، اضغط عليه قبل اختيار أداة الرسم.
* اضغط محيط الدائرة لعرض مركز X ومركز Y والقطر في أول لوحة الخصائص. اضغط ضلع المستطيل لعرض أبعاده وموضعه. لتعديل قيمة اكتبها واضغط «تطبيق».
* «التقاط» بيقرّب أركان المستطيل ومراكز الدوائر وأقطارها لأقرب مليمتر. عطّله أو اضغط Alt أثناء الرسم للمقاسات الكسرية. القيم المكتوبة في الخصائص بتحتفظ بالكسور.
* افتح الاسكتش بدبل كليك من الشجرة أو «تعديل الاسكتش». اختار حافة بعيد عن مقابض النقط واضغط Delete، أو اضغط «إنشائي» لاستبعادها من البثق. البنفسجي للإنشائي والبرتقالي للمحدد.
* من «قيود» اختار أفقي H أو رأسي V ثم خط، أو تساوي = ثم خطين أو قوسين، أو تطابق C ثم طرفين، أو متحد المركز O ثم دائرتين أو قوسين. التوازي // والتماس T متاحين كمان. اختار علامة القيد واضغط Delete، أو افتح «إدارة القيود» من الخصائص. لو الدائرة مقيدة بالكامل، فك بعدي مركزها قبل ربطه بمركز دائرة أخرى، أو فك قطرها قبل التساوي.
* البثق بيطرح المحيطات الداخلية في نفس العملية. علامة × حمراء بتحدد الأطراف المفتوحة والتقاطعات عند طلب البثق. أي تعديل يفسد مجسم مبني على الاسكتش بيترفض لحماية العمليات اللاحقة.
* لمسح عملية اختارها من الشجرة واضغط Delete أو كليك يمين ثم «مسح». راجع الأسماء قبل تأكيد المسح المتسلسل. Ctrl+Z بيرجع المجموعة بخطوة واحدة.

## تحريك الأجسام وتكرارها

ابدأ بملف قطعة عادي، ارسم اسكتش مغلق واعمل Extrude. من Bodies اختار الجسم وراجع المعاينة قبل Apply. المسافات بالمليمتر والمحاور عالمية.

* Move • Rotate يدور حول مركز صندوق الإحاطة أو نقطة XYZ، ثم يضيف الإزاحة. فعّل Include original للاحتفاظ بالأصل.
* Mirror يعكس حول مستوى عمودي على المحور المختار. اختيار X وموضع 50 يعني مستوى X = 50.
* Linear pattern يكرر بخطوة XYZ. زوّد Rows وحدد خطوة الصفوف لشبكة ثنائية الاتجاه.
* Circular pattern يدور حول محور يمر بالنقطة المحددة. اختر نقطة بعيدة عن مركز الأسطوانة لتوزيع ثقوب. في دورة كاملة لا تتكرر نقطة البداية. في القوس الجزئي يدخل الطرفان في العدد. الزاوية السالبة تعكس الاتجاه.

العدد يشمل الأصل، والحد 256 موضعًا لكل عملية. تجنب تداخل النسخ. الناتج مرتبط بالمصدر ويتعدل كوحدة واحدة. لتعديل عملية سابقة اختارها في الشجرة واضغط Edit operation.

للتجربة افتح Tests/Bolt-Circle.FCStd. اختار CircularBody وعدّل العدد من 12 إلى 6. المعاينة بتعرض أداة الطرح، وبعد Apply هتشوف الثقوب في القرص. لتغيير قطرها عدّل اسكتش الجسم التاني. استخدم Save as لحفظ تجربة منفصلة.

## Shell وDraft • تفريغ وإمالة

1. ابدأ بقطعة جديدة واسكتش مغلق ثم بثق. من الشجرة اختار الجسم المطلوب أو إحدى عملياته.
2. من مجسمات اضغط إمالة. حدّد وجهًا جانبيًا في النصف الشمال ووجهًا مستويًا مختلفًا من قائمة المرجع الثابت. الاتجاهات بين القوسين هي مركبات العمودي على الوجه. غيّر الزاوية أو اعكس الاتجاه وراجع المعاينة في النصف اليمين قبل التطبيق.
3. اضغط تفريغ واختار الوجه المطلوب فتحه. اكتب السُمك. الإعداد الافتراضي للداخل، ولزيادة الأبعاد الخارجية فعّل للخارج. المعاينة لا تغيّر الملف.
4. من الشجرة اختار Shell أو Draft واضغط تعديل الأوجه. تغيير كبير في عدد الأوجه أو ترتيبها يحتاج مراجعة التحديد.

## Bodies • أكتر من جسم في قطعة واحدة

1. بعد البثق الأول افتح أجسام ثم جسم جديد. ارسم على مستوى XY واعمل بثق تاني. الأجسام السابقة تختفي أثناء رسم أول محيط للجسم الجديد وتظهر بعد انتهاء الرسم.
2. اختار أي جسم أو عملية تابعة له من الشجرة لتنشيطه. كل جسم له اسكتشاته وعملياته. راجع موضع الجسمين قبل الدمج.
3. من أجسام اختار جمع أو طرح أو تقاطع. في الطرح الجسم الثاني هو اللي بيتشال من الأول. راجع المعاينة والحجم ثم طبّق.
4. مدخلات العملية تفضل موجودة في الشجرة. عدّل أبعادها لتحديث النتيجة، أو استخدم تراجع لاستعادة الجسمين بعد التطبيق. تقدر تستخدم النتيجة مع جسم آخر في عملية جديدة.

المسار مخصص لأجسام البثق العادية. إدارة الأجسام داخل قطعة مستقلة عن تجميع الألواح. اختيار الأوجه للتفريغ والإمالة ينطبق على جسم البثق نفسه، وليس على ناتج العمليات بين الأجسام أو ألواح الخشب. ما زال الجمع بين الأجسام المنفصلة ممكنًا كأجزاء منفصلة داخل نتيجة واحدة.

## Fillet وChamfer • تشغيل حواف القطعة

1. اضغط جديد، ارسم مستطيل في اسكتش، ومن مجسمات اضغط بثق وحدد السُمك.
2. من مجسمات اختار تدوير الحواف أو شطف الحواف. العملية الجديدة تتطبّق على آخر مجسم في شجرة القطعة.
3. اضغط على الحافة في عرض الاختيار. اضغط مرة تانية لإلغاء اختيارها أو استخدم قائمة الحواف وأطوالها بالمليمتر. تقدر تختار أكتر من حافة بنفس المقاس. لف المجسم بالسحب وقرّب بالعجلة.
4. أدخل نصف قطر التدوير أو مسافة الشطف المتساوية وراجع المعاينة قبل التطبيق. لعمل مقاسات مختلفة أضف عمليات متتالية. لإعادة التعديل اختار العملية من الشجرة واضغط تعديل الحواف.
5. تقدر تكمل اسكتش على وجه مستوٍ وتعمل قطع أو بثق. عند تعديل عملية قديمة تعرض النافذة ناتجها في ترتيبها بالشجرة، وتُحسب العمليات التالية بعد التطبيق.

الأدوات مخصصة لجسم PartDesign واحد مبني بالبثق العادي. ألواح Wood Base والتجميعات والمجسمات المستوردة خارج هذا المسار. راجع اختيار الحواف بعد تغييرات كبيرة في عدد الأوجه أو شكل الرسم. عينة Tests/Edge-Part.FCStd فيها تدوير لحافتين وشطف وفتحة نافذة.

## Assembly • تجميع الألواح

1. من تبويب تجميع اضغط تجميع جديد. حدّد العرض X والعمق Y والارتفاع Z وسُمك الخامة وخطوة الأصابع التقريبية وعرض القطع، ثم تطبيق الأبعاد.
2. اضغط إضافة لوح، اكتب الاسم وحدّد الاتجاه. X للجانبين والفواصل، Y للظهر والواجهة، Z للقاعدة والرفوف. البداية والنهاية تضعان اللوح على الحد الخارجي. تقدر تدخل المسافة بالمليمتر عن بداية المحور أو كنسبة من المسافة المتاحة بعد طرح السُمك. البرنامج يحتفظ بالنسبة عند تغيير الأبعاد.
3. جرّب قاعدة Z عند 0%، جانبين X عند 0% و100%، ظهر Y عند 100%، رف Z عند 50% وفاصل X عند 38%. كل لوح يمتد بين طرفي التجميع في الاتجاهين الآخرين.
4. اختار لوحة من الشجرة أو المجسم، وغيّر نوع كل وصلة مقابلة ثم اضغط تطبيق الوصلات. عند الحدود متاح أصابع أو ألسنة وفتحات أو تلامس مباشر. عند تقاطع لوحين داخليين متاح نص على نص بالاتجاهين. تحريك اللوح من طرف إلى الداخل قد يغيّر نوع الوصلة تلقائيًا لنوع متوافق.
5. تفكيك يباعد القطع بصريًا وتركيب يرجع العرض. عدّل المقاسات من Assembly. تصدير STEP يستخدم المواضع الحقيقية. DXF يفرد الألواح على صف بفاصل 12 مم وطبقة باسم المعرّف الداخلي لكل لوح. المسارات الداخلية قبل الخارجية لكل قطعة. راجع ترتيب القطع ومقاس اللوح قبل التصنيع.

الإصدار الحالي للألواح المستطيلة المتعامدة بسُمك موحّد. لا يدعم التقاطع الداخلي الثلاثي أو استيراد أجزاء حرة في التجميع. التعشيق اسمي من غير خلوص إضافي، وتعويض عرض القطع في DXF فقط. جرّب عينة قبل التصنيع وراجع إمكانية التركيب وترتيبه.

## عينات الثني • Hinge lab

1. اختار ثنية من الشجرة واضغط عينات الثني من الخصائص أو تبويب تصنيع. عرض منطقة الشقوق بيتحسب من زاوية الثنية ونصف القطر والسُمك. العينة مستقيمة بنفس عرض الشريط حتى لو خط الثنية مائل.
2. مقارنة الأشكال بتعرض ستة أنماط بنفس المسافة بين الصفوف. مقارنة المسافات بتعرض نفس الشكل بست مسافات. العينة الثالثة بتستخدم القيمة الأساسية والفروق بين العينات حسب الخطوة المحددة.
3. غيّر ارتفاع العينة وطول الطرفين وأبعاد الشقوق. علامة الاختيار بتحدد العينات اللي هتتصدر. لو الإعدادات غير مناسبة للعينة أو للثنية، البرنامج بيعرض السبب ويستبعد العينة.
4. تصدير عينات DXF بينتج ملف مستقل بمسارات مفتوحة لكل نمط، وفتحات تعريف دائرية ومحيطات مغلقة مع تعويض Kerf. الترقيم ثابت حتى لو استبعدت عينات. عدد الفتحات في الطرف الأيسر هو رقم العينة. قطر الفتحة الاسمي 3 مم. المسافة بين حدود مسارات العينات 6 مم. سيب هامش مناسب حول المجموعة على اللوح.
5. زر استخدم بينقل النمط وإعدادات الشقوق للثنية المختارة فقط. التراجع متاح. أبعاد طرفي عينة الاختبار وارتفاعها لا تغير أبعاد المنتج.

### ملفات تجربة الإصدار

- افتح Tests/Living-Hinges.FCStd واختار Wood Bend 2 للمقارنة. اللوح التجريبي 360 × 125 × 4 مم. عرض القطع في الملف 0.2 مم، وهو افتراض للتجربة.
- Tests/Hinge-Samples.dxf بالترتيب من 1 إلى 6 مستقيم متبادل، موجة، مورس، سداسي، متعرج، سلّم. المسافة 2.5 مم.
- Tests/Pitch-Samples.dxf موجة بمسافات 2 و2.25 و2.5 و2.75 و3 و3.25 مم. في الملفين طول الشق 18 مم، والجسر 1.8 مم، والهامش 1 مم، وارتفاع العينة 70 مم وطول كل طرف 30 مم.
- قارن العينات من نفس الخامة وبنفس اتجاه العروق. ثبّت معايرة الماكينة وعرض القطع قبل الاختبار. ما فيش نمط معتمد للإنتاج من تجربة الشاشة وحدها.

## معاينة الطي • Fold study

من تصنيع أو خصائص الثنية افتح معاينة الطي. حرّك شريط الزمن أو اضغط تشغيل. اختار حركة متزامنة أو بترتيب الشجرة، وعدّل كل ثنية بشكل مستقل من الشريط الجانبي. وضع المشروع يرجع لوضع اللوح قبل فتح النافذة. تقدر تلف المجسم وتقرّب وتخفي الشقوق. الإغلاق يحافظ على بيانات المشروع.

المعاينة بتحافظ على طول السطح في منتصف السُمك، وبتعرض المسارات على وجهي اللوح. الحركة توضيح هندسي لا يحسب الإجهاد أو التلامس أو صلاحية الخامة. محرك المجسمات يعيد حساب الوضع النهائي عند الطي والفرد الحقيقيين.

## شقوق الثني • Living Hinges

1. اختار Wood Bend من الشجرة ثم شقوق الثني من الخصائص أو تبويب تصنيع. كل ثنية بتبدأ بدون شقوق، بما فيها الملفات القديمة.
2. اختار مستقيم متبادل، موجة، مورس، سداسي، متعرج أو سلّم. المعاينة بتعرض شريط الثنية مفرودًا ومكبّرًا حتى لو اللوح مطوي. اتجاه العرض على طول الخط.
3. اضبط المسافة بين مراكز الصفوف وطول الشق وعرض الخشب بين الشقوق وهامش الحافة بالمليمتر. طول الشق هو امتداده على محور الصف، وقد تقصر الشقوق عند الحواف. مورس يقسم الامتداد إلى شق قصير وآخر طويل. الفراغ بين نهايتين متتاليتين يساوي عرض الخشب المطلوب زائد Kerf. أدخل عرض القطع المقاس في Wood Base.
4. تطبيق يحفظ إعدادات الثنية وحدها. إلغاء يترك الإعدادات كما هي. لإزالة الشقوق اختار بدون شقوق ثم تطبيق.
5. اضغط فرد من تبويب تصنيع لفرد جميع الثنيات. راجع الخطوط الداكنة ثم اضغط DXF. الخط الذهبي لثنية بدون شقوق دليل عرض فقط.

كل طبقة HINGE_01 أو HINGE_02 إلخ فيها مسارات ليزر مفتوحة بدون إزاحة جانبية. طبقة CUT للمحيط والفتحات المغلقة مع تعويض Kerf. راجع استيراد الطبقات واتجاهات القص في برنامج الماكينة، وتجنب إغلاق الشقوق تلقائيًا أو تعويض عرض القطع مرتين. اختبر عينة من نفس الخامة قبل الإنتاج. المعاينة تعرض مسارات على السطح، ونموذج الطي لا يحاكي إجهاد الخشب أو يفرّغ الشقوق في STEP.

## ثنية خشب • Wood Bend

1. اعمل Wood Base وأضف الفتحات النافذة قبل الثني. اختار الوجه العريض ثم ثنية خشب من الخصائص أو من تبويب تصنيع.
2. اسحب على الوجه بالزر الشمال بأي ميل. الخط يلتقط الأفقي أو الرأسي في حدود درجتين. الميل صفر للخط الرأسي و90 للأفقي، والموقع هو المسافة الموقعة من أصل الاسكتش في اتجاه العمود على الخط.
3. عدّل المركز والزاوية ونصف القطر الداخلي في المعاينة. غيّر إشارة الزاوية لعكس الانحناء أو بدّل الطرف المتحرك. اضغط تطبيق أو إلغاء.
4. اضغط Add bend أو إضافة ثنية. هتشوف اللوح مفرود مؤقتًا وخطوط المراكز السابقة باللون الذهبي. اسحب خط جديد ثم طبّق لطي الكل. Esc قبل السحب يلغي وضع الرسم.
5. اختار الثنية المطلوبة من الشجرة ثم تعديل الثنية. زر الفرد أو الطي في الخصائص يغيّر الثنية المحددة وحدها. أزرار تبويب تصنيع تتحكم في اللوح كله. تطبيق التعديل يطوي الثنية المعدّلة.

كل منطقة ثني لازم تعدّي بين حافتين مستقيمتين بدون ما تقطع ركن أو فتحة أو منطقة ثني تانية. الثنية المائلة تستخدم مقاطع متتابعة لتقريب السطح المنحني. راجع الشكل النهائي بعد تطبيق المعاينة. اعمل الفتحات قبل الثني. الطول المحايد يساوي مقدار الزاوية بالراديان مضروبًا في مجموع نصف القطر الداخلي ونصف السُمك. هذا تقدير هندسي يحتاج اختبار خامة.

## لوح خشب • Wood Base

1. افتح Part جديد وارسم محيطًا مغلقًا. اختار الاسكتش أو وش أول Extrude من نفس الجسم.
2. من Model أو Fabrication اختار Wood Base. حدّد الخامة والسُمك وزاوية العروق واضغط Apply. زاوية الصفر موازية لمحور X المحلي للاسكتش، وخامة MDF بدون عروق.
3. لتغيير السُمك اختار Wood Base من الشجرة. لتغيير المحيط استخدم Edit profile وعدّل أبعاد الاسكتش. يظل البثق نفسه مصدر السُمك.
4. للفتحات استخدم Cut مع Through All. التصدير من Fabrication ثم DXF. مسارات CUT بالمليمتر في إحداثيات الاسكتش، والفتحات تسبق الحد الخارجي. تتحول المنحنيات إلى مقاطع مستقيمة بانحراف مستهدف 0.005 مم.
5. اترك Kerf بصفر إذا كان برنامج الماكينة يعوضه. عند إدخال عرض القطع الكامل يطبّق التصدير نصفه للخارج وحول الفتحات للداخل. عاير القيمة على عينة من خامتك.

هذه المرحلة للوح واحد مسطح. راجع المسارات خصوصًا الأركان الضيقة قبل التصنيع. العروق تمثيل بصري واتجاه محفوظ في الملف. أدوات الثني والتعشيق المخصصة للوح لم تكتمل بعد.

## التحرير المباشر

اختار Sketch من الشجرة بعد إنهاء الرسم. اضغط «عمودي على الرسم» لو المستوى مائل. اسحب الرقم لتغيير موضعه فقط، أو اضغط عليه مرتين لتغيير القيمة بالمليمتر أو بالدرجة. اسحب المربع الصغير عند الطرف أو المركز لنقل النقطة ضمن حدود القيود. Esc أثناء السحب يلغي الحركة. احفظ المشروع لحفظ ترتيب الأبعاد. استخدم زر أبعاد لإظهار الأرقام أو إخفائها.

- أزرق • الاسكتش لسه فيه درجات حرية. بعض النقاط ممكن تكون ثابتة بالفعل.
- أخضر • Fully Defined. مفيش حركة حرة متبقية. تقدر تعدّل قيمة بُعد حاكم.
- أحمر • المحرك أبلغ عن خطأ أو قيود زائدة. راجع القيود.

لون حالة التقييد يخص الاسكتش كله. لون نص الأبعاد يميز المقاس الحاكم من القياس المحسوب. إضافة قياس حاكم لخط مقيد بالفعل قد يرفضها المحرك. مواضع التسميات محفوظة كإزاحات عرض بالنسبة للرسم.

## Direct editing

Select a sketch in the tree and choose Normal to sketch. Drag a label to move it without resizing. Double-click a value to edit it. Drag a handle to move an endpoint or center within its constraints. Esc cancels a drag. Blue means under-defined, green means fully defined, red indicates a solver issue. The status and DoF count apply to the whole sketch.

## الأبعاد وأدوات التعديل

افتح Tests/Dimensioned.FCStd واختار Sketch من الشجرة. زر أبعاد فوق مساحة الرسم يخفي ويظهر الأرقام. الأبعاد الصفراء مرتبطة بقيود رقمية والقياسات الفاتحة محسوبة. مع بُعد ذكي اختار خطًا أو قوسًا أو دائرة لتعديل المقاس. المقاسات بالملليمتر والزوايا بالدرجة. لو عايز تضبط رقم موجود للمسافة أو الزاوية عدّله من الخصائص.

- مسافة • اختار عنصرين بالقرب من الطرفين المطلوبين. في الدائرة يستخدم المركز.
- زاوية • اختار خطين، وأدخل قيمة بين صفر و١٨٠. الاتجاه حسب ترتيب رسم الخطين.
- توازي أو تماس • اختار العنصرين تباعًا. لو فيه قيد متعارض ارجع وراجع القيود. التماس يحتاج قوسًا أو دائرة.
- قص • اضغط على الجزء المطلوب حذفه بين التقاطعات. جرّبه قبل البثق.
- إزاحة • محيط مغلق واحد. جرّب ٥ مم للخارج أو قيمة سالبة للداخل.
- انعكاس • اختار محور X أو Y المحلي للاسكتش.

الانعكاس والإزاحة يصنعان اسكتشًا جديدًا قابلًا للتعديل من خطوط وأقواس، دون ربط تلقائي لاحق بالأصل. الأبعاد توضيحية في مساحة العمل، وليست رسومات تصنيع قابلة للطباعة. اتجاهات العرض المائلة قد تسبب تداخل بعض الأرقام. يفضّل النظر عموديًا على مستوى الرسم.

## Dimensions and sketch editing

Select Sketch in Tests/Dimensioned.FCStd. Use Dims to toggle annotations. Gold values drive geometry and pale blue measurements are computed. Smart Dimension edits a length, radius or diameter. Gap uses the nearest endpoint of each picked element or a circle center. Angle measures two directed lines. Parallel and Tangent take two selections. Trim removes a picked section between intersections. Offset and Mirror create separate, editable copies on the sketch plane with no ongoing link to the source.

## رسم خط وقوس في اسكتش واحد

1. اضغط جديد ← اسكتش ← خط. انقر البداية ثم النهاية. كل نقرة تكمّل خطًا جديدًا من نهاية السابق.
2. بدّل إلى قوس، اختار نهايته ثم حرّك الماوس واضغط لتحديد نقطة على الانحناء. للقوس المنفصل اضغط أولًا نقطة البداية. ارجع إلى خط للتكملة.
3. زر التقاط يتحكم في Snap للخط والقوس. المربع البرتقالي وشريط الحالة يوضحان الالتقاط قرب البداية والأصل والنهايات ومنتصف الضلع ورؤوس الوجه المحدد ونقاط شبكة XY. استمر بالضغط على Alt لتعطيله مؤقتًا. الاتصال بين الأطراف والأفقي والرأسي قيود محفوظة. المنتصف والشبكة ورؤوس الوجه تساعد على وضع النقطة فقط.
4. ارجع للبداية لإغلاق المحيط تلقائيًا، أو اضغط إنهاء لحفظ مسار مفتوح. Backspace أو كليك يمين للتراجع عن آخر نقرة. Esc يلغي الرسم الجاري قبل حفظه. البثق والقطع يحتاجان محيطًا واحدًا مغلقًا.
5. اختار الاسكتش من الشجرة ثم «بُعد ذكي». مرّر المؤشر على الخط أو القوس أو الدائرة، واضغط عندما يتلون العنصر. أدخل الطول أو نصف القطر أو القطر بالمليمتر. كرر الأمر لكل مقاس. للزوايا والمسافات استخدم «زاوية» أو «مسافة».
6. مجسمات ← بثق. اختار وجهًا مستويًا، ارسم دائرة بالسحب، ثم قطع ← نافذ بالكامل. افتح Tests/Arc-Part.FCStd من البرنامج لتجربة تعديل ملف العينة.

## Line and arc workflow

New → Sketch → Line. Click successive ends. Switch to Arc, click its endpoint and then a point on the curve. Switch back to Line and click the start to close. Backspace steps back. Esc discards an unfinished chain. Finish keeps an open path. Select the sketch and use Smart Dimension on a line, arc or circle. Model → Extrude, then select a face, drag a circle and choose Cut → Through all.

شغّل Start-Zayed-Studio.cmd من مجلد ZayedStudio. النافذة باسم Zayed Studio. الواجهة Qt ومساحة العرض VTK وOpenGL. تعتمد هذه النسخة على مكتبات Python وFreeCAD وOCCT الموجودة في P1/cad للحسابات فقط. احتفظ بالمجلد. يفتح Legacy-P28.cmd الواجهة القديمة بشكل منفصل.

## أول تجربة
- العينة Loft تفتح للتجربة. اختار Sketch001 وغيّر Diameter ثم Apply. أول حفظ للعينة يطلب اسمًا جديدًا.
- الشمال للتحديد والرسم. اضغط البكرة واسحب للدوران، ومع Shift للتحريك. السحب باليمين للتحريك كمان خارج الرسم. أثناء الرسم، سحب البكرة بيحرّك المنظر مع تثبيت اتجاه المستوى. لف البكرة للتقريب عند المؤشر. F لاحتواء الجسم، و7 علوي و1 أمامي و3 جانبي. زر اللوحات يوسّع مساحة الرسم.
- اضغط جديد ← اسكتش ← مستطيل واسحب من ركن للركن. اختار بثق وأدخل 10 مم.
- اسكتش ← دائرة، اسحب من المركز للخارج داخل حدود اللوح. اختار قطع بعمق 12 مم. لو عاوز وجه تاني اضغط عليه قبل الرسم. الوجه المحدد يظهر بالبرتقالي. اختار من الخصائص «ارسم دائرة للقطع» أو «ارسم مستطيل للبثق» واسحب بالماوس. اضبط العمق ثم تطبيق، أو إلغاء للاحتفاظ بالاسكتش فقط. تقدر تختار نافذ بالكامل للقطع. لو هترسم دائرة للبثق أو مستطيل للقطع اختار الأداة من تبويب اسكتش ثم العملية من مجسمات.
- جرّب Tests/Side-and-Top.FCStd للقطع الجانبي والعلوي، وTests/Cap.FCStd لقطع مرتبط بسطح Loft. الرسم على وجه يحتاج سطحًا مستويًا، ومقطعًا واحدًا مغلقًا، ونتيجة من جسم واحد. المعاينة تعيد حساب العملية عند تغيير العمق. جرّب على نسخ قبل التصنيع.
- للتشكيل ارسم مقاطع منفصلة قبل البثق واستخدم نقل مقطع لتحديد Z. اختر Loft وحدد الترتيب أو Sweep مع المقطع أولًا والمسار ثانيًا. الدوران حول أحد المحاور العامة. المنحنيات بإدخال النقاط.
- تصنيع يشمل العلبة والصاج ذي الثنية الواحدة مع فرد وطي وتقدير التكلفة. طبّق التغييرات قبل التصدير. DXF مخصص لهذين النوعين فقط.
- احفظ المصدر بصيغة FCStd. ملفات STEP وSTL وBlender مشتقة من الأشكال المعروضة. Blender 4.4 ينشئ نسخة Mesh بالمليمتر في الخلفية ولا ينقل المعادلات أو شجرة التصميم. انتظر انتهاء التصدير قبل الإغلاق.

## النطاق
نسخة تجريبية بمستند واحد. لا تدعم كل أوامر الاسكتش والقيود والتجميع في الواجهة القديمة. استخدم نسخًا من ملفاتك عند الاختبار. لا تعتمد على العرض وحده لضمان مقاسات التصنيع.
