# Desktop 0.12 · Fold study

- PASS Tests/flex_engine.py. Checked zero pose, sampled surface distances and bounds against OCCT in three combinations including swap and an oblique bend. Maximum sampled error 0.00000253 mm. The independent constant-width bend check covered both angle signs at five progress levels. The 101 numerical pose evaluations took 1.13 s on this run, excluding rendering. No claim about frame rate.
- PASS Tests/flex_test.py. Opened the live dialog, played and paused, scrubbed an ordered sequence, changed the third bend independently, toggled paths, reset, checked settings and undo state unchanged. Folded and unfolded the document, checked 166 surface traces on two sides and 83 single DXF paths. Fold-Study.png is an actual 90 percent frame.
- No material compliance, fracture or collision simulation.
