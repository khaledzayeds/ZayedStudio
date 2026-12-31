# 0.42 | Sketch picture

## Trace an outline

1. Choose Sketch and a plane, select a planar face, or double-click an existing sketch. Select **Picture** and open a PNG, JPEG or BMP.
2. For a dimensioned reference, click the ends of a known span. Use the wheel to zoom and drag to pan before clicking. Type the actual length in **Distance mm**, then press Tab. A new first point resets the current pair. Alternatively set the entire **Width mm**. Height follows the aspect ratio.
3. Center X and Y are in the sketch's local millimetres. Angle turns around the picture center. Set Opacity and Apply. Picture settings affect the underlay only.
4. Zoom into a detail. Click Spline or Bezier, place points and click the first point again to close the contour. Turn Snap off for free tracing. Adjust the amber control points. Finish the sketch, then Extrude the closed profile.
5. Double-click the sketch in the tree and select Picture again to reposition, hide or remove it. Removal preserves the CAD curves. To replace a picture remove it and select Picture again.

## حدود الاستخدام

الصورة مرجع للرسم اليدوي، ومش بتتحول تلقائيًا لمسارات قص. كل اسكتش بيدعم صورة واحدة مضمّنة في ملف المشروع. أكبر ضلع في الصورة المحفوظة بيوصل إلى 3072 بكسل. تغيير مقياس الصورة بعد الرسم مش بيغيّر أبعاد المنحنيات. دقة المعايرة بتعتمد على اختيار النقطتين وعلى دقة الصورة. لو الصورة فيها منظور، مسافة واحدة مش هتصحح المنظور.

## Reproduction

Run picture_engine with the repository engine runner. Run picture_test in the Qt test harness with the English UI. By default it generates a local ellipse fixture. Set STUDIO_PICTURE to a local orchid JPEG to exercise the optional trace. The 100 mm calibration span in this example is illustrative. The original artwork and the private capture stay outside Git.

## Results

- Passed picture_engine, shapes_engine and planes_engine. Verified 90° local rotation, YZ placement, undo and pixel persistence after reopen.
- Qt automation passed picture_test with the [ellipse](Picture42.png) and a local orchid detail. The same nominal span yielded widths of 200.0000 and 200.2422 mm from the clicked pixels. Both closed splines extruded 3 mm. Camera zoom survived switching to Spline. Image edits after reopen preserved volume and Finish restored the dependent solid. The old planes_test passed again.
- Fixed two initial failures before rerunning, Qt enum lookup in the viewer and the Path import order in the engine test. No manual fabrication or full assembly validation.
