# 0.41 assembly acceptance | Vector Painter Manticore Ornament

The local 3 mm set and its assembly guide are the reference. The adjacent HTML preview is for a different thickness. Do not add the source artwork, derived CAD models or previews to the repository.

| Check | Status |
|---|---|
| Original SVG and DXF through Panels from drawing | Passed in 0.42.2 via panel reader, with SVG also imported through automated Qt controls |
| Local separation of SVG strokes | 22 exterior contours, 63 interior contours, 187 open score paths |
| Desktop import of the separated cuts | Passed with all 22 numbered 3 mm extrusions after reopen |
| Reference positioning | Script-assisted in a separate local project. Two slotted supports spaced 35.6334 mm apart, radial members, legs, overlay layers and two inclined wings |
| Reopening in Studio | Passed. The desktop showed 22 separate single-solid extrusions and 16 groups of score curves. Checked the side and perspective views |
| Contact | Initial wing orientation and diagonal insertion depth corrected. A sampled prism intersection check still estimated small overlaps up to about 0.85 mm³ per pair. No physical fit test |
| Flat sheet output | Reopened both projects and read back 85 closed CUT contours and 187 open ENGRAVE paths per nested DXF. See [mixed panel notes](Mixed42.md) |
| End-to-end acceptance | Pending. Assemble from the mixed drawings with general UI tools, validate score attachment during mating, check interferences and physical fit |

The reference poses are fixed placements. The face overlays include estimated offsets. Score paths are separate lines for display. No kerf compensation, cut file release or physical fabrication is implied.
