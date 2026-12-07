# DI alternate forms in Paldea and DLC encounters

**Lead hold.** Release the encounter replays only after the W12 `w12-sv-pokemon-03-b` seal and a passing [W12 -03b Wild Zone replay](paldea-w12-03b-wild-zone-01-spec.json). Each encounter variant mounts that W12 build and W16 `overlay-v6`. Keep each original replay's other prerequisites. All counts below are static projections from the retained private Violet fixture. The stock Scarlet wild counts use its Scarlet edition mask.

## Recovered and withheld

Each number counts a source encounter row, trainer, or raid as indicated. Gains compare the same profile and double-battle policy before and after `--w12 03b`. Every previously emitted row or trainer still appears.

| Wild generator | Stock recovered | Compass recovered | Edition rows still unplaced, stock / Compass |
| --- | ---: | ---: | --- |
| AC original delivery fixture | 1 of 1 deferred probes | — | 0 deferred probes. The new layer exercises 665/18 and checks its evolution 666/18. |
| AO Paldea | +16 to 356/426 | +30 to 475/588 | 70 / 113. Named locations account for 39 / 50. The remaining rows have no eligible point. |
| W5D Kitakami | +3 to 245/246 | +3 to 258/258 | 1 / 0. |
| W5D Terarium | +29 to 247/250 | +33 to 325/335 | 3 / 10. Six Compass rows have unresolved locations. |

All emitted wild keys have exact W16 v6 stems. Decoding the staged encounter binaries gave 7 distinct keys in the four AC layers, 328 stock or 416 Compass across the two AO layers, and 327 stock or 387 Compass across the four W5D layers. The AO Poco arrivals contain none of the newly recovered rows.

| W6T area and policy | Stock before → after | Compass before → after | Still withheld, stock / Compass |
| --- | ---: | ---: | --- |
| Paldea, skip doubles | 250 → 269 (+19) | 209 → 269 (+60) | 4 / 4 already owned by W6C |
| Paldea, doubles as singles | 250 → 269 (+19) | 210 → 269 (+59) | 4 / 4 already owned by W6C |
| Paldea plus DLC, skip doubles | 282 → 304 (+22) | 231 → 295 (+64) | 4 W6C each, plus 60 / 69 doubles |
| Paldea plus DLC, doubles as singles | 327 → 364 (+37) | 283 → 364 (+81) | 4 / 4 already owned by W6C |

With doubles as singles, both profiles emit 35 Kitakami trainers and 60 Terarium trainers. Fourteen previously placed Compass trainers also regain their own double party after using a stock fallback. All 77 Paldea Compass doubles now use their full party.

| CV raid catalogue | Previously eligible | Eligible with -03b | Recovered | Still withheld |
| --- | ---: | ---: | ---: | --- |
| Stock Violet | 524 | 547/661 | +23 | 113 with missing moves, 1 with no moves |
| Compass Violet | 585 | 623/756 | +38 | 132 with missing moves, 1 with no moves |

The earlier +21/+36 counts excluded two playable rows per profile whose exact model has a single catalogued sex. The final projection sets that sex on the encounter. The postgame fixture selects 78 raids and stages 63 stock or 65 Compass arenas. The two stock Poco replay tiers still choose base forms. The recovered Paldea 1-star and 5-star candidates need moves outside the replay's stock move set.

## Static verification and lead gates

The generators accept `--w12 03b` and write fresh `-f3` stages on D:. W6T supports stock and Compass, `--dlc`, and either `--doubles skip` or `--doubles singles`. All eight form-stage rebuilds matched their private files and manifests. All seven existing pre-DI W6T stages passed the same check without the option. Stock Paldea doubles-as-singles has no separate pre-DI seal. Its default rebuild produced 250 trainers. All 16 W6T fixtures and the W5D self-test passed.

[Default fixture tests](DI_default_test.py) matched complete AO v05, W5D v02, and dated stock and Compass CV stages byte-for-byte. AC's original writer reproduced the full v02 tree, including its plan and all three layers, from its recorded terrain points and source receipts. A separate default run against today's W4 inputs built three layers over 35 areas. It skips the later streamed world and DLC manifests that lack independent terrain tile lists. Use Python 3.12 with `-B DI_default_test.py -v` from this directory.

After the W12 seal, verify all 33 distinct pending raid model configs (19 stock, 31 Compass, with overlap) with this read-only command from this directory. It verifies each exact plain model config against the final manifest before it can supply the arena's bousou config. The seal receipt is currently absent.

```powershell
python -B CV_raids.py check-form-cfgs stock-violet-a67e2bbb94-02-f3 compass-violet-e01f8d2aab-02-f3
```

## Fresh replay specs

Each link reuses an existing replay route. BF lint passed for 12 of 16. All four W5D controls passed payload preflight. Their BF lint still requires the missing W12 -03-b and regional W4D manifests and flags a possible Windows path-length issue. Rerun `python -B .pc-work/BF_spec_lint.py <spec>` on those four after both seals. The seven W6T controls passed their static dry checks, including travel tables. The four CM controls still await their W4D worlds.

| Existing route | Fresh specs |
| --- | --- |
| AC table delivery | [665/18 probe](DI_ac-w5-form-read-f3-spec.json) |
| AO Poco, after W5R lottery proof | [Stock](DI_bd-poco-v05-f3-spec.json) · [Compass](DI_bd-poco-compass-01-f3-spec.json) |
| W5D Mossui, after W5R zone-05 and Kitakami W4D | [Stock](DI_w5d-k1-mossui-s2-f3-spec.json) · [Compass](DI_w5d-k1-mossui-02-f3-spec.json) |
| W5D plaza, after W5R zone-05 and Terarium W4D | [Stock](DI_w5d-b2-plaza-s2-f3-spec.json) · [Compass](DI_w5d-b2-plaza-02-f3-spec.json) |
| W6T Paldea, after W6C NPC proof, stock trio first | [Stock trio](DI_w6t-trio-a02-t1-f3-spec.json) · [Compass trio](DI_w6t-compass-trio-a01-t1-f3-spec.json) · [Compass doubles as singles](DI_w6t-compass-double-ds01-t1-f3-spec.json) |
| CM Mossui, after W6C proof and Kitakami W4D | [Stock](DI_cm-k1b-mossui-s01-t1-f3-spec.json) · [Compass](DI_cm-k1b-mossui-c01-t1-f3-spec.json) |
| CM plaza, after W6C proof and Terarium W4D | [Stock](DI_cm-b2b-plaza-s01-t1-f3-spec.json) · [Compass](DI_cm-b2b-plaza-c01-t1-f3-spec.json) |
| CV Poco arena, after W6C NPC and CR arena proofs | [1-star](CV_cv-poco-raid-1s-04-f3-spec.json) · [5-star](CV_cv-poco-raid-5s-04-f3-spec.json) |
