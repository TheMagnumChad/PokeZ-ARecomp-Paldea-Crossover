# XB doorway disposition

The sealed 04 census supersedes WO item 2. Its 38 reciprocal rows comprise 22 door-stage routes, an Academy route, six DY shops, the player house, seven excluded pairs and one Zero Gate placeholder. KN/UM already imported the 14 rooms cited in WO. The separate KN checkpoint is absent here, so the new stage inherits the sealed 04 files.

| Reciprocal endpoint | Remaining dependency |
| --- | --- |
| Zero Gate upper / a_w23_i01 | Use UV's actual upper gate and integrate its Area Zero progression chain. |
| Research station 1 / a_w23_i11 | Mount the crater's shared exterior leaf and register the staged station. |
| Research station 2 / a_w23_i12 | Mount the crater's shared exterior leaf and register the staged station. |
| Research station 3 / a_w23_i13 | Mount the crater's shared exterior leaf and register the staged station. |
| Research station 4 / a_w23_i14 | Mount the crater's shared exterior leaf and register the staged station. |
| Locked Zero Lab / a_w23_i21 | Mount the crater rim and bind the locked variant and its progression state. |
| Unlocked Zero Lab / a_w23_i21_2 | Mount the crater rim and bind the unlocked variant, preserving the return height offset. |
| Mossui Community Center / a_t10_i01 | Resolve the active Kitakami root, patch both exterior aliases and register the existing room and its tables. |

The 14 return-only records each lack a placed exterior endpoint with a matching reciprocal map-change record. They are a_c01_sandwich04, a_t02_i01 through a_t02_i09, and a_t03_i01 through a_t03_i04. The inherited private audit identifies each missing exterior contact. Importing those interiors alone cannot close their routes.

Use the private xb-ce-01 and xb-city-01 ingredients with oy-doors-05. The new ingredients retain existing door keys and remove the Center and menu-only storefront room files, area registry rows and exterior contacts. The existing in-place service work owns menu-only interactions. Build from the sealed ingredients using XB_doors.py ingredients. The original CE generator currently stops at its historical 407-file Academy precondition.

The current shared build contains a p1_wrlv exterior root. Its effective violet-station-assets store lacks the Mesagoza p1_msc1 root and the staged DY/UM room roots needed for these replays. Existing UM examples start from independent exteriors and do not establish continuous three-door routes. Each future shared-build crossing must show a distinct furnished interior, followed by the corresponding storefront after return and player movement on the field.


