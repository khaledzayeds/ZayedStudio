# Zayed Studio 0.39 · Curves to solids

The example is a stylized five-petal study. It tests a general design workflow. It does not trace the orchid, import artwork or add engraving. All dimensions below are in mm.

## Build by hand

Start a new part. In **Curves → Bezier**, make one open curve per row. Select **New XYZ** before entering each additional point, click **Add XYZ** and apply after three points. Selecting an existing point edits it instead. The middle coordinate is a control point. The curve bows towards it.

| Section | Start | Control | End |
|---|---|---|---|
| A | 5, −1, 0.25 | 5, 0, −0.25 | 5, 1, 0.25 |
| B | 22, −10, 11 | 22, 0, 5 | 22, 10, 11 |
| C | 43, −18, 15 | 43, 0, 7 | 43, 18, 15 |
| D | 58, −14, 9 | 58, 0, 5 | 58, 14, 9 |
| E | 64, −2, 9.2 | 64, 0, 8.8 | 64, 2, 9.2 |

1. In **Surfaces → Surface loft**, select A and B, then **+ Section** for C, D and E. Keep all curves running from negative Y to positive Y. Leave straight sections off.
2. Select the surface and open **Surfaces → Thicken**. Enter 0.8, inspect **Reverse direction**, then leave it off and apply. The feature accepts a whole Studio surface. If an offset folds back on itself, try a smaller value or a gentler curve.
3. **Bodies → Circular** uses Z, 360°, five total, pivot 0,0,0 with body center off. This makes five separate linked solids.
4. Edit the third Bezier in the tree. Select point 2 and change Z from 7 to 3. All five petals should change.
5. In **Curves → Polyline 3D** use these X,Z pairs with Y always zero. (0,−55), (2,−55), (2,−9), (4,−5), (8,−2), (9,3), (7,6), (4,8), (0,9). Tick **Closed** and apply.
6. With the polyline selected use **Model → Revolve**, Z, 360°. In **Bodies → Union** choose the radial pattern and revolved core. The result should have one solid. This is a fused part, not an assembly with movable joints.

## Desktop acceptance

[Open in Studio](Petals39.FCStd) · [Thickness](Thickness39.png) · [Radial copies](Petals39.png) · [Final part](Flower39.png)

The automated Qt desktop run in petal_test.py used the real ribbon, point entry fields, section selectors and Apply buttons. It edited the control point via the feature API and saved and reopened via document calls. It did not test freehand tracing. A periodic 100-second diagnostic stack dump appeared during the run, which continued through completion. Performance remains unqualified.

- Initial compound volume assertion failed. On curved offset geometry, the compound integral differed from the sum of its instances. The inspector now sums individual pattern solids. All five matched the source after its volume changed from 1254.347 to 1253.607 mm³.
- Initial native fusion gave only 3001.268 mm³ versus the full preview of 9217.986 mm³. Toggling Refine did not fix this. Pattern booleans now evaluate both whole shapes with persistent source links. The original volume guard remains active.
- Rerun passed with a single valid solid at 9217.986 mm³ and one visible result after reopening. No manual model repair.
- The first independent thickness test stopped at a missing Path binding. Moving the import after FreeCAD fixed the test. The rerun passed.
- After reopening the saved project, changing thickness to 1 mm rebuilt a valid single solid of 10796.375 mm³. This change was discarded to retain the 0.8 mm example. A separate local STEP round trip returned one valid solid of 9217.505 mm³, a measured difference of 0.0052%. The editable project is the reference.
- Final targeted engine run passed 7/7 with assembly_engine, body_engine, compound_engine, mate_engine, pattern_engine, sections_engine and thicken_engine. The compound test changes the copy count after reopening for Union, Subtract, Intersect and Slot.
