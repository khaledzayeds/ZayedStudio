# Desktop 0.53 · sketch interaction

Windows, 1366 × 745 maximized, isolated QtTest desktop session using the bundled CAD runtime. Automated UI interactions and fixture geometry. This was a targeted run, not the entire regression suite.

Run in this order in one window to cover a modal editor followed by a fresh drawing gesture.

| Test | Result | Coverage |
| --- | --- | --- |
| handles_test | PASS | Drag, double-click, Fully Defined, persist label, linked pad and pocket |
| foundation_menu_test | PASS | Cancel and confirm cascade, undo, draw rectangle, delete badge, toggle construction, delete edge, open endpoints |
| sketch53_test | PASS | Mixed freedom colors, label layout, Ctrl selection, parallel and deletion, circle equality, quadrant targets and alignment |
| auto_sketch_test | PASS | Rectangle and circles in one sketch, centers, snap toggle, Finish |
| sketch52_test | PASS | Moved pad and pocket, resize, reopen, linked copy, rotation, undo and redo |
| workspace_test | PASS | View cube, grouped edits, search, English and Arabic panels |

Earlier runs failed at the rectangle badge after handles_test. A pending double-click release consumed the first drawing release. Resetting the pending flag on a new press before checking drawing mode fixed the sequence. The layout also needed a minimum size and owned button rows to avoid overlap on reselection. The 100-second diagnostic watchdog printed a stack during the combined run. All six tests reached PASS END and the harness exited normally.
