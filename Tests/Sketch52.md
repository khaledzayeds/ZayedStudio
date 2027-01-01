# Desktop 0.52 — sketch placement

Windows, isolated FreeCAD runtime, QtTest and direct model fixtures. The drawing and editing coordinates follow rigid replacement transforms while the driving sketch stays local.

| Test | Result | Checked |
| --- | --- | --- |
| sketch52_test | PASS | Move preview and Apply, rectangle endpoints against displayed solid vertices, face circle position, local drawing coordinates, width 80 to 96 mm, FCStd reopen, linked copy, direct Move, Undo and Redo, second body selection and Cancel, rigid follower |
| linked48_test | PASS | Linked component motion |
| manager50_test | PASS | Existing sketch, extrusion and pocket workflow |
| pattern_test | PASS | Direct move, mirror and pattern workflow |
| auto_sketch_test | PASS | Multiple profiles and Finish |

The first run printed a diagnostic stack during manager50_test and continued to PASS END. The first two tests were rerun after adding owner-based component selection. No physical machining or manual acceptance. The screenshot precedes the width change. The sample file contains the edited width. Picture overlays, spline dragging, mating and multi-output pattern editing were not independently exercised on moved parts.

Local evidence in E:/Codex2/Studio52-Review is outside version control.
