# 0.41 | Reference geometry

## Try it in Studio

1. On Top, sketch a 110 × 60 mm rectangle, Finish and Extrude 3 mm.
2. Select the upper face. Open **Plane** (Reference plane), select Offset and enter 12 mm. Keep **Start sketch in new body** checked and Apply. The sketch sits at Z = 15 mm.
3. In Sketch choose **Convert** (Convert entities). Pick Face and click the base's top face. Click again to deselect. Apply, Finish, Extrude 3 mm. The second plate starts 12 mm above the first plate's upper surface.
4. On the new top face choose Plane → Angle. Pick a straight edge of that face and set 45°. Apply and sketch a wing. Finish and Extrude. Double-click a plane in the tree to change its definition.
5. Change Width on the original sketch to 140 mm. Both plates should be 140 × 60 × 3 mm, each 25,200 mm³. Save and reopen.

For a blank sketch at zero offset use **New body on face**. To create just a plane, clear the checkbox. Select it later and use **New body sketch**. Midplane takes two separated parallel faces. Three points takes three non-collinear vertices in selection order.

## حدود التجربة

التحويل داخل اسكتش مفتوح بيضيف مراجع مرتبطة. عدّل المقاس من القطعة الأصلية. اختيار حافة واحدة بيدي خط مفتوح، فلازم تكمل محيط مغلق قبل البثق. خارج الاسكتش التحويل بيستخدم أمر تحويل الوش الكامل. اختبرنا تغيير الأبعاد مع بقاء شكل المراجع، وتغيير عدد الأوجه أو إزالة حافة محتاج مراجعة مستقلة.

This fixture checks linked construction across separate bodies. It does not check physical fit, mates, collision clearance or toolpaths. Full Manticore acceptance remains [open](Manticore41.md).

## Validation

- Engine tests passed for planes, context, bodies, foundation and sections. The planes test covers all four frames, invalid inputs, a single projected edge, face projection, 45° → 60°, undo/redo and source size edits before and after reopening.
- Automated Qt desktop tests passed for planes_test and context_test. The first two attempts at the new test addressed Height by index and then clicked a field container. The corrected test types into Width and clicks Apply. Both plates measured 140 × 60 × 3 mm at Z = 0 and 15 mm. The 45° wing reopened as a valid solid of 4,800 mm³. The diagnostic watchdog printed a stack during the slower run. Both tests reached PASS END.
- [Offset preview](Offset41.png) · [Angle preview](Angle41.png) · [Studio result](Planes41.png) · [Editable project](Planes41.FCStd)
