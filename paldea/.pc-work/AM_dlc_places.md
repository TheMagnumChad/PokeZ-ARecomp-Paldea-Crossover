# AM · DLC place objects for W4

W4's full static filter retained 124 roots across the Kitakami and Blueberry resident scene trees. Seven are positioned anchors and 117 belong to the resident area collision scenes. The audited trees yielded zero positioned building or prop donors.

| Violet field | Numbered scenes checked | Roots passing W4 | Positioned anchors | Resident area collision roots | Place donor scenes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `field_1` · Kitakami | 8 | 64 | 4 | 60 | 0 |
| `field_2` · Blueberry | 15 | 60 | 3 | 57 | 0 |

The census follows typed `SubScene` pointers from Task Y's field roots. Each selected `_0.trscn` is byte-identical to its `_1.trscn` sibling. The fields share the fly-landing scene, so the table represents 22 distinct members. Five linked flying-course ring groups are recorded as `.trsog` links outside the scene census.

The positioned roots are bare SceneObjects from the map-change scenes and one flying-course scene. Each has its exact XYZ and a candidate tile in both grids. The tile IDs follow the bounds in all 32 decoded terrain roots. The two grids have identical world X/Z extents, so the manifest leaves the field-to-grid selection to Task AI. On tile edges it follows W4's convention, with minimum X and maximum Z inclusive.

The resident area collision roots all have a translation within 0.01 world units of the origin. Every root resolves one unique `.trcol` with an audited compressed-mesh shape. Their root pivots do not locate the referenced area shapes within the grid. The manifest retains the transforms and collider paths with null tile assignments. Collision footprints and walkable surfaces were outside this census.

## W4 importer handoff

Read `private/chatgpt/AM/AM_dlc_places_01.json` on D: and take `fields[field].place_donor_scene_paths` for place geometry. Both lists are empty. `w4_static_scene_paths` contains the exact paths accepted by the type filter, including the reference-only area collision and anchor scenes. The current `W4_city.donors(place, budget)` accepts Paldea-style place codes. For a manifest-backed path list, feed the numbered members through `W4_area_import.resolve()` and then `W4_city.static_roots()` before dependency closure. This task supplies a census for that interface and leaves the shared importer untouched.

The JSON records source member hashes, root ordinals, names, XYZ, node types, resource paths and grid candidates. Regenerate with Tera Python using `-B .pc-work/AM_dlc_places.py` and `PYTHONIOENCODING=utf-8`. Re-running with identical sources verifies the existing 114,283-byte output. Separate DLC town streaming sources remain unresolved. Native behavior is untested.
