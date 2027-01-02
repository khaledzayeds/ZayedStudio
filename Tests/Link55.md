# Desktop 0.55 · adaptive assembly

Targeted automated checks in an isolated desktop fixture. Run send54_test before link55_test to generate House54.FCStd, then review55_test on the generated House55.FCStd. Keep the generated documents outside version control.

- PASS link55_test. Qt clicks for the first width link and the right wall mate, engine calls for the remaining six dimension expressions and four planar mates. Verified removal and cycle rejection. Base 120 × 90 → 175 × 112, save and reopen, then 100 × 75 mm. Six visible solids, 15 pairwise volumes below 0.00001 mm³, four walls touching floor and roof, right and rear edges tracked, 3 mm positive roof overhangs and centered circular window.
- PASS linked_engine. Linked thickness and width, pattern and slot update, undo/redo, reopening and unlink.
- PASS mate_test. Three linked components, edit and resize, reopen and STEP.
- PASS sketch53_test. Selection-based constraints, annotation spacing and snapping.
- PASS review55_test. Empty review returned a status hint. Interference on House55.FCStd reported 15 pairs checked and 0 clashes. The desktop launcher also logged READY with House55.FCStd visible.

The combined GUI run printed a 100-second diagnostic stack before reaching PASS END for each test. Runtime is not a performance benchmark. Fixed offsets assume 3 mm stock and 60 mm wall height. No laser or physical fit test.
