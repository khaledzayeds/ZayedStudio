# Hilal · hanging lantern study

A dimensioned reconstruction inspired by the supplied pointed arch and hanging lantern references. Nominal 3 mm birch, 164 × 78 mm plinth, 210 mm assembled height. The design uses a square lantern with four decorated panels, two plates, an octagonal hanging eye, one arch with an integral hook, two slotted braces and a plinth. The decorative motifs and dimensions were redrawn. The reference did not specify real sizes.

## Assembly order

1. Cross the two braces with the open notches in the feet of the arch. Seat all seven bottom tabs and the four brace tabs in the plinth.
2. Alternate the two opposite pairs of finger-jointed walls. Fit the floor with its round opening below the walls. The opening is 20 mm across.
3. Fit the eye to the two central roof slots, perpendicular to the arch. Test hanging the eye on the hook before seating the roof on the walls. Dry fit before bonding.
4. Test a slot and tab on scrap stock. The DXF is nominal, with no beam compensation, adhesive allowance or measured material clearance. The virtual assembly checks final position only. Physical assembly and load capacity are untested.

## Files

- [Zayed Studio assembly](Hilal.FCStd) contains eleven separate solid features with individual placements. They are generated solids. There is no editable sketch history, motion joint or automatic nesting feature.
- [Laser contours](Hilal.dxf) in mm. Sheet layout 400 × 235 mm. CUT layer only, each part's internal contours before its outline. No machine settings included.
- [Generator](../Engine/lantern_parts.py) supplies local contours, orientation and flat layout. [Builder](lantern_engine.py) creates the solids and exports the profiles. Curves use polygonal approximations. [Desktop capture](lantern_test.py) loads the saved model in Zayed Studio.

## Verification

The generator validated the unique profile faces and single-solid extrusions, checked the sheet bounding boxes for separation, then saved and reopened all 11 parts. No final pair overlap exceeded 0.00001 cubic mm. The STEP round trip returned 11 solids in a valid shape with bounds (−82, −39, 0) to (82, 39, 210) mm. The desktop test loaded 11 meshes. [Studio screenshot](Hilal-Studio.png)

An independent ezdxf read returned 199 closed CUT polylines with 3,143 vertices, zero audit errors and zero repairs. All coordinates matched the SVG within 0.00001 mm after reversing its vertical axis. The actual cutting envelope is 389 × 223 mm. Keep the document scale at 1:1.

## ملاحظات التجربة

المقاسات تقديرية من الصور. سمك الخشب المفترض ٣ مم. جرّب تعشيقة على نفس الخامة قبل قص اللوح كله، واضبط تعويض عرض شعاع الليزر حسب الماكينة. ركّب الدعامتين في القوس، ثم ثبّت المجموعة في القاعدة. ركّب الواجهات بالتبادل على أرضية الفانوس. جرّب تعليق الحلقة في الخطاف قبل تثبيت السقف. التجميع الفعلي وقوة التحمل لم يتم اختبارهما.
