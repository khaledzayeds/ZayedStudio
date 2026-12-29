# Desktop 0.22 validation

Windows and FreeCAD 26.3. Automated checks only. The original user project is outside the fixture list.

Final run on 2026-12-29 passed 19/19 engine scripts in one invocation of Test-Engine.cmd, exit 0. Modules were assembly, bend, body, chain, coupon, direct, edge, edge_holes, face, flex, foundation, hinge, multi, pattern, relations, shell, sketch20, stability and wood. The previously intermittent multi-bend failure did not recur. Eleven separate desktop and integration checks listed below passed across runs after fixing the test setup.

## Reproduction

Run `Test-Engine.cmd` from the repository root. It discovers every Tests/*_engine.py, creates an isolated workspace, profile and child process per test, checks exit status and completion output, then cleans up. The timeout is 600 seconds per test. Failures do not stop the remaining tests. Supply one or more module stems for a subset. The runner does not invoke GUI tests or Tests/suite.py. Hinge, coupon and flex checks use the committed baseline files, independently of test order.

## Stability checks

- stability_engine verified geometry and constraint label offsets after single deletion, batch deletion, constraint deletion and undo. It checked reordered and reversed lines, accepted touching copies and rejected overlapping diagonal and out-of-plane rows. It allowed a resize with an unrelated invalid pattern and rolled back a resize with that pattern dependent on the sketch.
- The desktop tests used QtTest in a separate window. stability_test verified numeric input filtering, numerical Blender version ordering, failed process cleanup and removal from pending jobs. edge_holes_test, sketch20_test, sketch20_tools_test, foundation_test, foundation_menu_test, pattern_test and desktop_test passed.
- startup_test deliberately removed the example from the test search path. Ctrl+S was blocked during initialization, the missing example produced an expected diagnostic, and a new document opened.
- label_delete_test dragged an EdgeRight dimension with QtTest, selected two other circles with Ctrl, sent Delete, verified the label within four pixels of its target, then verified Undo, Redo and the saved offset after reopening.
- export_test produced nonempty STEP and STL files. Blender saved and reopened a temporary file, verified dimensions, polygon counts and millimetre units, and the job removed its temporary mesh directory.
- Initial test harness issues included a missing Foundation.FCStd in the scratch directory, the startup test importing tempfile before CAD initialization and the original runner matching its own discovery glob. The foundation sequence regenerated the fixture, startup imports were reordered, and the runner is now run_engines.py.

## Linear pattern measurement

Tests/pattern_bench.py times three calls to body_pattern.build per case on the same laptop. Includes shape creation, collision checks and result validation. Excludes application startup, rendering and document recompute. The source is a 10 mm cube.

| Copies and step | 0.21 median | 0.22 median |
| --- | ---: | ---: |
| 64 at 10 mm | 2.566 s | 0.682 s |
| 256 at 12 mm | 3.122 s | 2.807 s |

Load varies between runs. These measurements do not establish interactive frame rate. Exact overlap checks still run synchronously and dense circular patterns may still be slow. The sweep prunes separated bounds and only linear arrays reuse results for equal grid displacements. Scoped validation covers dimension edits and selected sketch operations. Unscoped transactions retain full-document checks.
