[Home](../index.md) › Build › Print
[← Materials](materials.md) · [↑ Docs home](../index.md) · [Assembly →](assembly.md)

# Print

Print the two case halves in PLA with these settings.

| Setting | Value |
|---|---|
| Material | PLA |
| Layer height | 0.2 mm |
| Wall loops | **5** (walls = 2.0 mm; the clip beams are recessed to 1.4 mm = solid lines) |
| Infill | 15 % |
| Supports | none |
| Elephant-foot compensation | 0.15 mm |
| Files | `stl/5deg/chocofly_case_{left,right}_5deg.stl` or `stl/8deg/…_8deg.stl` |

## Layer-friendly heights

Flat heights are whole 0.2 mm layers (floor 2.0, foot pockets 0.6, seam strip 1.0, battery rim 2.4,
rail lead-in 0.4, rail bumps at 1.0). The outer round is cut in 0.2 mm steps. Narrow gaps are wider than one
0.4 mm line (slits 0.6, shield gap 0.5). `lip_clear` (0.1) is half a layer: it prints as 0 or 0.2 mm, so
check the snap with the coupon.

## Test prints

| Print | File | Purpose | Export command |
|---|---|---|---|
| **Clip coupon** (≈ 10 min) | `stl/5deg/test/clip_test_coupon_5deg.stl` | check the snap ([PT-01](../develop/test-plan.md#physical-tests-manual-beforeafter-the-full-print)) | `python3 tools/export_stl.py --tilt 5 --part clip_test` |
| **Trial cut** | `stl/5deg/test/trial_cut_5deg.stl` | check the supports and the tilt before the full half ([PT-00](../develop/test-plan.md#physical-tests-manual-beforeafter-the-full-print)) | `python3 tools/export_stl.py --tilt 5 --part trial_cut [-D 'trial_x=[-142,-22]']` |

Both test prints are exported on request only.
The trial cut is a full-depth strip of the left half (`trial_x` = −142 … −22 mm): the 4 ribs, 11 pads, front and back walls and 5 clips.

---

[← Materials](materials.md) · [↑ Docs home](../index.md) · [Assembly →](assembly.md)
