# Desktop 0.56 · first UI delivery

Windows, 1366 × 768 display, maximized client 1366 × 745, drawing canvas 1115 × 535. Automated Qt interaction in an isolated copy and visual review of the Design and Sketch captures. Run send54_test and link55_test to generate House55.FCStd before stage56_test.

- PASS stage56_test. English and Arabic, all five stages and sketch row, zero horizontal scroll range, upcoming tools off and on, command search inventory and rectangle from Design. Design row size hints 1165 and 1137 px respectively. The first Arabic pass expanded the window to 1772 px. Bounding the menu bar corrected it.
- PASS studio51_test and classic49_test. Plane picker, tree plane selection, search dispatch, stages and roadmap. Updated navigation expectations for the new UI. A visibility assertion just after rebuilding the UI needed an event-loop wait. The roadmap listed 235 disabled entries.
- PASS workspace_test. View controls, grouped dimension edit, undo, bilingual panels.
- PASS auto_sketch_test and sketch53_test. Rectangle, circles, snap, finish, labels and relations.
- PASS link55_test. Dimension links, planar mates, sizing and reopening the earlier assembly.

The 100-second diagnostic timer printed a stack during the combined run. Each listed case reached PASS END. This is not a Linux or multi-DPI certification. Selection commands, guidance and unaided two-panel DXF acceptance belong to the second delivery.

## Second UI delivery

- The active sketch commands use explicit submenus. Pattern contains only linear and circular patterns. Search indexes the long labels and both sets of ribbon aliases in English and Arabic. The upcoming tools toggle reserves its space. Menu width follows the localized font metrics.
- Compact layouts move tools to More and retain file and undo commands in File and Edit. Source bodies carry a Source suffix. Assembly components have placement tips. The default cyan palette varies across solids. The guidance row exposes shortcuts for selected faces, sketches, bodies and components.
- Nesting → Arrange → Manufacture keeps the current layout in the same dialog. Export before closing it. Closing discards that preview. Manufacture → Laser setup also supports starting directly there. Assembly has no laser setup or DXF in the ribbon or overflow.
- Windows Qt scale factors 1.25 and 1.5 passed stage56_test at 1093 × 596 and 911 × 497 logical pixels on a 1366 × 768 display. Both languages, five stages and sketch, menu bounds, visible ribbon labels in search, fixed search geometry after toggling upcoming tools, visible guidance and zero horizontal scroll. These runs change QT_SCALE_FACTOR for the process only.
- Targeted engine tests passed 5/5 via Tests/run_engines.py with body_engine, flat_engine, motion_engine, panel_engine and smart_engine. The full 49 were not repeated for this UI change.
- PASS stage56_test at 100% (1366 × 745 client) with the same checks. Visual inspection caught an obsolete hide on the guidance strip. Removed it and asserted visibility on every page.
- PASS acceptance56_test at 100%. Start in an empty document and drag rectangles using projected mouse coordinates. Extrude 100 × 60 and 80 × 36 profiles to 3 mm, select a face and clear it using the selection row, send both bodies to Assembly, select the second in the tree and position it using the move panel. Pick the edge and face with Qt mouse events. Apply three tabs, arrange, switch to Manufacture and export DXF. Parsed five closed CUT polylines with bounds 60 × 100, 39 × 80 (including tabs) and three 3 × 10 slots. Saved Panels56.FCStd. The test sets numeric fields via Qt and supplies the output path instead of opening the native file picker. This is automated interaction. Unaided user acceptance remains open.
- PASS smart_test after restoring the full Arabic Joinery label. The diagnostic timer dumped a stack after 100 seconds of combined execution. All three tests completed with PASS END.
