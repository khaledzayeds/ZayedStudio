# Assembly review · 0.45

## Desktop workflow

1. In Assembly, open **Interference**. The scan uses visible solid objects at their assembled positions. A multi-solid feature counts as one component. Touching faces do not count. Volumes above 0.000001 mm³ are listed in descending order. Stop cancels between checks. Incomplete scans cannot establish clearance.
2. Select a row to isolate the pair. Drag to orbit and use the **Explode** slider to separate the display along each part's offset from the group centre. **Assemble** restores the group. Esc or Close restores the original camera and actors. This visual aid does not plan a collision-free insertion path. Concentric centres can remain together.
3. **Prepare for laser** opens the complete visible set, including when a pair is isolated. Enter sheet width, height, stock thickness, spacing and kerf. **Arrange** flattens supported constant-thickness plates, packs one sheet by bounding rectangles and shows cut and score paths. Select a part to zoom in and inspect its size and counts. Select **Full sheet** to return. DXF and SVG export the full sheet. Changing any setting invalidates the preview.
4. For legacy standalone Score wires, the exporter looks for one matching top surface on a simple vector panel within 0.05 mm of the plane and outline. Ambiguous or unassigned groups block export. Keep score geometry attached to new profiles. Inspect output before machining.

## Verification

- Passed targeted engine runs for review_engine, face_engine, flat_engine, mixed_engine, order_engine and reseat_engine. Qt runs passed navigation45_test, review45_test on both fixtures, assembly_pick_bench and smart_test. The 100 second watchdog printed stack snapshots during long runs. Completion markers were checked separately.
- Qt mouse checks covered stationary camera on left drag, orbit on middle drag, pan with Shift + middle and right drag, wheel zoom, rectangle, extrusion, selection, circle and cut. During planar drawing middle drag pans.
- Face943 on the largest local panel (944 faces), milliseconds for chooseFace after the world point is known, four consecutive calls. Before 9699, 9037, 9358, 13406. After 978, 166, 155, 185. This excludes opening, mouse hit testing and the separate reference search. Same point, same device, different runs under variable load. No competing application was benchmarked.

- Synthetic common volumes checked against CAD booleans at 30°, 90° and 120°, plus parallel stock, face contact, invalidated selection after translation and rejection of orphan scoring.
- Local assembly fixture, kept outside Git. 22 components, 231 pairs, 29 positive volumes including 8 below 0.01 mm³. These are observations of this placement. The test does not certify fit or determine whether interference is intentional.
- Qt automation isolated a pair, exploded to 85%, restored positions, selected a part in the layout, exported DXF and SVG, and invalidated the layout on kerf change. DXF readback on a 600 × 400 mm sheet, 3 mm stock, 3 mm spacing and zero kerf found 85 CUT and 187 ENGRAVE entities. No physical cut. No correction to the original project.
- Reproduce with Tests/run_engines.py and the Desktop Qt test runner. review45_test uses synthetic plates by default. For the local fixture set STUDIO_ASSEMBLY to its FCStd path and run assembly_pick_bench and review45_test on a working copy. The fixture test writes screenshots and sheet files next to that copy.
