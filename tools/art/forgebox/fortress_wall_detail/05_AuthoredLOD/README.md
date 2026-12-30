# Authored visual parapet LODs (candidate)

Original 02_Detail FBX and 03_WeatheredLookdev blend/materials remain untouched. `Wall610_AuthoredLOD.blend` contains original weathered scene plus independent named LOD meshes. Use only its new FBX files as visual LODs. Core (516 straight/1768 curved triangles), foundations and scupper remain original. Do not generate collision from these reduced meshes.

| Module | Original tris | LOD1 | LOD2 |
|---|---:|---:|---:|
| Straight A | 7080 | 3816 (53.90%) | 2184 (30.85%) |
| Straight B | 7320 | 3928 (53.66%) | 2232 (30.49%) |
| Curve A | 11376 | 6200 (54.50%) | 4568 (40.15%) |
| Curve B | 11544 | 6272 (54.33%) | 4576 (39.64%) |

LOD1: authored octagonal masonry blocks without the recessed side bevel rings. LOD2: rectangular blocks without chamfer corners. All end-touching blocks preserve source geometry in full, including arrises and seam faces. All individual merlons, keyhole slits, crowns, courses, and bounds are preserved. Random material UV offsets are sourced from the original generation sequence. Curved variants conservatively hold all 24 intervals; accepting 40% instead of forcing 30% retains the deformation quality.

Manifest entries 1 and 2 have FBX paths, material slot names/order Dress,Crown, measured triangles, pivot, bounds, roundtrip. All eight imported again with **zero measured bound difference**, origin identity, exact quantized seam vertices, matching slot order, nondegenerate UV and full 24 curve cuts. Actual ray checks before export preserve 10 merlons, slits A/B, 0.9m crenellation low walls, 1.6m high crown and 6.48m central clearance. Verified only in Blender here; runtime seam/collision and LOD transitions must be checked in UE by wall engineer.

Straight_comparison.png and Curve_comparison.png: actual direct renders using 03 weathered materials, two adjacent A/B modules on one side, **bottom LOD0, middle LOD1, top LOD2**; bent at 31.07m radius. Reduced levels retain overall shape and slit pattern, losing stone arris depth intentionally for distance. No synthetic image or replacement concept. See build.log and verify_render.log.
