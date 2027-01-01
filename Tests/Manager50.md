# Desktop 0.50 — left manager

Windows, PySide6 QtTest on a visible 1366 × 745 window, isolated project copy on E. Automated mouse and keyboard input. No manual acceptance or full suite run.

| Test | Result | Coverage |
| --- | --- | --- |
| manager50_test | PASS on rerun | Top profile, switch to tree mid-preview, Esc without Pad, Extrude, through Cut, tree and properties in both languages |
| classic_part_test | PASS | Classic part workflow |
| linked48_test | PASS | Linked movement |
| slot47_test | PASS | Tab and slot face selection |
| workspace_test | PASS | View cube, tree search, sketch dimensions, Undo, Arabic layout |
| auto_sketch_test | PASS | Multiple profiles, selection, exact centers, Finish |
| bend_test | PASS | Bend preview, applying, fold, unfold, tree edit |

The viewport remained at (296, 231), 1070 × 471 across the manager checks. Camera position and parallel scale matched before and after depth commands. Volume went from 60000 to 59214.60 mm³ after the through cut.

The first manager run failed the Esc assertion inside the timer callback, before the nested command loop unwound. Added explicit tree Escape handling and checked cleanup after returning from the command, with a watchdog for a stuck editor. The harness also emitted periodic stack dumps during long runs. All listed tests reached PASS END. The other five earlier checks preceded the final Escape and Wood Base adjustments. Wood Base was not separately exercised.

The manager test writes Extrude50.png, Cut50.png and Tree50.png beside the test in the isolated copy. Keep local screenshots outside version control.
