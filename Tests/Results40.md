# Desktop 0.40 · Orchid study

[Model and guide](Orchid40.md). Windows desktop, FreeCAD 26.3 kernel and Qt automated events in an isolated copy on E.

- orchid_test built six editable patches, a curved stem and a cylindrical hub through actual ribbon commands, numerical fields and pasted control rows. All eight solids were valid after save and reopen. Each patch met the hub at zero minimum distance in a separate kernel check. The bodies overlap intentionally. This does not certify manufacture or a single fused solid.
- The initial visibility assertion ran before the ribbon was shown. A Qt event wait before testing visibility fixed this. The final run reached PASS END. Periodic 100-second diagnostic stack dumps occurred during the long runs.
- After adding mesh reuse, orchid_edit_test loaded that model, dragged the central pole of one wing by a simulated mouse gesture and verified geometry and display-cache invalidation. Changes were discarded. The original construction run predates this last viewport optimization.
- Five of five targeted engine tests passed with run_engines.py guides_engine pattern_engine sections_engine thicken_engine compound_engine. No full suite claim.
- Guided surfaces use three Bezier control rails and manual tangents. Automatic continuity across adjoining patches is outside this build.

## Timings in seconds

Orchid viewport rebuild using the same eight unchanged bodies with the cache cleared or retained in cold/warm/warm/cold order. Cold 3.667 and 3.491. Warm 0.168 and 0.186. Medians 3.579 and 0.177. This measures a repeated scene, not document opening.

To isolate the pattern change, the same CAD process alternated body_pattern.build from 303a4d0 and the new version in old/new/new/old order. Each pass reopened Petals39.FCStd, built its circular pattern and changed the thickness to 0.82 mm. All four final volumes were 9375.3963 mm³.

| Wall time | Old runs | New runs | Old median | New median |
|---|---|---|---|---|
| Pattern calculation | 13.248, 8.839 | 0.972, 1.909 | 11.044 | 1.440 |
| Full model change | 27.836, 27.126 | 32.325, 24.364 | 27.481 | 28.345 |

These are small samples on a busy system. Full rebuild latency remains open. Earlier separate runs with concurrent tests varied widely, including a 47.64 s rebuild median.
