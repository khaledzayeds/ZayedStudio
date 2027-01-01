# 0.46 · Panel orientation and activity

## تجربة من مشروع فاضي

1. افتح New ثم Assembly ثم Panels from drawing. اختار ملف SVG أو DXF. اختبرنا ملف SVG مقاس 3 مم من التصميم المحلي. راجع 22 قطعة و63 فتحة و187 خط تحزيز قبل التطبيق.
2. اختار Birch وسمك 3 مم. اختار كل قطعة من القائمة. في تجربة القبول استخدمنا مستوى XY. حقول X وY وZ بالملليمتر بتحدد مكان مركز مستطيل حدود البروفايل الأصلي على سطح بداية البثق.
3. أدخل زاوية Z داخل المستوى ثم الميل في حقلي X وY. الترتيب الرياضي على النقطة هو Z ثم Y ثم X في الإطار المحلي للمستوى. استخدم المعاينة من الجانب. مثلًا، على مستوى XY، دوران X بمقدار 90° يوقف اللوح رأسيًا.
4. اضغط Apply ثم احفظ الملف واقفله وافتحه. اختار Extrude ثم Place panel لتعديل الموقع. مع التعديل، تفضل مسارات التحزيز في الإحداثيات المحلية للوح.
5. استخدم Assembly ثم Interference. افحص كل زوج قبل التصنيع. جرّب Explode وAssemble. من Prepare for laser استخدم Arrange ثم راجع المسارات والتعويض قبل التصدير.

## حالة التشغيل

يظهر اسم العملية والوقت في شريط الحالة أثناء فتح المشروع، إعادة البناء، التحديد، إنشاء الألواح، الحفظ، فحص التداخل، التوزيع وتصدير اللوح. الأرقام بتعدّ العناصر المعالجة، مش تقديرًا للوقت المتبقي. في الفحص بيتحسب تجهيز كل جزء ثم كل زوج. لو واجهة Qt قادرة تستقبل الأحداث، بيظهر تنبيه انتظار بعد خمس ثوانٍ من غير تحديث. استدعاء هندسي واحد متزامن ممكن يوقف حركة المؤشر والعداد لحد ما يرجع. آخر حالة معروضة لا تثبت إن العملية مستمرة أو إن البرنامج تعطّل.

## Local evidence

Targeted runs passed tilt_engine, mixed_engine and panel_import_engine. Qt tests passed activity_test, panel46_test, navigation45_test and assembly_pick_bench. The local harness initially loaded an older Core and missed the optional SVG dependencies. It was synchronized with the checkout and P1/vector_deps before rerunning. Corrected test assumptions included measuring the actual polygon area rather than the rotated bounding rectangle. The activity bar now paints immediately when the total changes.

### Performance sample

This is a workflow comparison, not a renderer ranking. The render area, representation and APIs differ. Timings include redraw requests and software overhead. Applications were already running at the start of file timing. System load varied during the runs. Each motion sample averages eight automation steps.

| Application | Input | Open to drawing (s) | Orbit (ms/step) | Pan | Zoom |
|---|---|---:|---:|---:|---:|
| Studio | FCStd, visible 3D assembly | 14.4–26.0 | 78–108 | 67–111 | 71–119 |
| Blender 4.4 | OBJ, 22 objects, 17,268 triangles | 1.07 | 115 | 103 | 97 |
| SOLIDWORKS 2024 SP5 | STEP import into assembly, 22 components | 284.5–514.7 | 347 | 193 | 148 |

Studio used an 897 × 536 canvas and Blender used 1128 × 643. The SOLIDWORKS COM run used the application view at its default size. Both exchange files contained the solid geometry, without standalone scoring guides. STEP import time is not a native SLDASM opening time. Blender selected a mesh triangle, which does not exercise CAD face resolution. Studio's four final Face943 calls after obtaining the world position took 679, 169, 121 and 132 ms. Additional benchmark calls and watchdog reports are excluded from those samples.

Automated Qt controls populated a blank project from the owner's SVG. A local test supplied known transforms from the earlier fixture to the position and angle widgets. It did not author the profiles by hand or solve mates. After save and reopen, 22 panel pivots and normal directions matched the target within 0.001 mm and 0.001 vector norm respectively. The reference point is the original profile centre, since the centre of a rotated bounding box may move. The test exported SVG and DXF. DXF readback found 85 CUT and 187 ENGRAVE paths. The source, fixture-specific coordinates and generated files remain local.

The 231 pair checks found 29 overlaps. A separate sensitivity study offset material boundaries inward by half an assumed uncompensated beam width. For 0, 0.10, 0.15 and 0.20 mm the counts were 29, 20, 20 and 20. This approximation assumes constant 3 mm thickness and does not measure the user's stock or laser. It does not authorize a production cut.
